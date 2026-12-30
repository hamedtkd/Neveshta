"""Neveshta fork speech tools. CLI, opt-in authenticated API and MCP stdio."""
import argparse, subprocess, base64, json, os, pathlib, sys, tempfile, threading, wave, contextlib, secrets, hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import engine

MAX_TEXT=10000
LOCK=threading.Lock()
ENGINES={}
def studio_ready():
    # Probe the local cache only. Do not initialize PyTorch just to open the dialog.
    try:
        from huggingface_hub import try_to_load_from_cache
        from importlib.util import find_spec
        if not all(find_spec(name) for name in ("chatterbox", "torch", "perth", "pkg_resources")):
            return False
        for name in ("conds.pt", "ve.pt", "s3gen.pt", "grapheme_mtl_merged_expanded_v1.json", "t3_mtl23ls_v2.safetensors"):
            if not isinstance(try_to_load_from_cache("ResembleAI/chatterbox",name),str):
                return False
        pkuseg=pathlib.Path(os.environ.get("PKUSEG_HOME",pathlib.Path.home()/".pkuseg"))/"spacy_ontonotes"
        if not all((pkuseg/name).is_file() for name in ("weights.npz","features.msgpack")):
            return False
        return isinstance(try_to_load_from_cache(engine.STUDIO_REPO,"t3_fa_expressive.safetensors",revision=engine.STUDIO_REV),str)
    except (ImportError, OSError, ValueError):
        return False

PERSIAN_PRESETS={"persian-mana":"mana","persian-parisa":"parisa"}

def fast_python():
    return engine.ROOT.parent/"fast"/"Scripts"/"python.exe"

@contextlib.contextmanager
def speaker_for(model, voice, reference):
    if model=="fast":
        yield voice
    elif voice in PERSIAN_PRESETS:
        if reference is not None:
            raise ValueError("Choose either a synthetic preset or a custom WAV")
        if not fast_python().is_file():
            raise ValueError("Install Fast to use Persian synthetic presets")
        # Only a fixed synthetic phrase is used. Never read a previous recording.
        with tempfile.TemporaryDirectory(prefix="neveshta-preset-") as tmp:
            path=pathlib.Path(tmp)/"prompt.wav"
            cmd=[str(fast_python()),str(pathlib.Path(__file__).resolve()),"tts","--model","fast",
                 "--voice",PERSIAN_PRESETS[voice],"--output",str(path),
                 "--text","سلام، امروز حالت چطوره؟ من که آماده‌ام با هم بریم قدم بزنیم."]
            subprocess.run(cmd,check=True,timeout=120,capture_output=True)
            with wave.open(str(path)) as src:
                if not 3<=src.getnframes()/src.getframerate()<=20:
                    raise RuntimeError("Unexpected synthetic voice duration")
            yield str(path)
    else:
        yield str(reference) if reference else None

def catalog():
    return {"fast":{"voices":list(engine.VOICES),"ready":all((engine.ROOT/p).is_file() for p in engine.ASSETS),"device":"cpu"},
            "studio":{"voices":["default",*PERSIAN_PRESETS,"reference"],"ready":studio_ready(),"device":"cpu/cuda","reference_required":False}}

def generate(req):
    text=req.get("text")
    if not isinstance(text,str) or not text.strip() or len(text)>MAX_TEXT:raise ValueError("Text must contain 1–10000 characters")
    model=req.get("model","fast"); voice=req.get("voice","mana")
    speed=float(req.get("speed",1)); pitch=float(req.get("pitch",0)); emotion=float(req.get("emotion",.55))
    if not (.7<=speed<=1.3 and -.3<=pitch<=.3 and .35<=emotion<=.7):raise ValueError("Parameter out of range")
    if model not in ("fast","studio"):raise ValueError("Unknown model")
    reference=req.get("reference")
    if model=="studio" and reference is None and (req.get("consent") or voice=="reference"):
        raise ValueError("Select an authorized reference WAV or use the default voice")
    if model=="studio" and reference is not None:
        if req.get("consent") is not True or not reference:raise ValueError("A custom voice requires a reference WAV and explicit consent from speaker")
        reference=pathlib.Path(reference).resolve(strict=True)
        if reference.suffix.lower()!=".wav" or reference.stat().st_size>10_000_000:raise ValueError("Reference must be a WAV under 10 MB")
        with wave.open(str(reference)) as src:
            duration=src.getnframes()/src.getframerate()
            if not 3<=duration<=20:raise ValueError("Reference must be 3–20 seconds")
    elif model=="fast" and voice not in engine.VOICES:raise ValueError("Unknown fast voice")
    device=req.get("device","auto")
    if device not in ("auto","cpu","cuda"):raise ValueError("Invalid device")
    import numpy as np
    # Serial inference avoids concurrent GPU/CPU allocations.
    with LOCK,contextlib.redirect_stdout(sys.stderr),speaker_for(model,voice,reference) as speaker:
        key=(model,device if model=="studio" else "cpu")
        if key not in ENGINES:
            ENGINES.clear()
            ENGINES[key]=engine.Fast() if model=="fast" else engine.Studio(device)
        runtime=ENGINES[key]
        parts=[]
        for chunk in engine.chunks(text):
            segment=runtime.synth(chunk,speaker,speed,pitch,emotion)
            if not segment.size or not np.isfinite(segment).all():raise RuntimeError("Invalid model audio")
            parts.extend([segment,np.zeros(2400,dtype=np.float32)])
        if not parts:raise ValueError("No readable speech")
        audio=np.concatenate(parts[:-1])
    import io
    buf=io.BytesIO()
    with wave.open(buf,"wb") as target:
        target.setparams((1,2,24000,0,"NONE","not compressed"))
        target.writeframes((np.clip(audio,-.99,.99)*32767).astype("<i2").tobytes())
    return buf.getvalue()

def encode_mp3(data):
    import imageio_ffmpeg
    r=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-hide_banner","-loglevel","error","-f","wav","-i","pipe:0","-c:a","libmp3lame","-b:a","128k","-f","mp3","pipe:1"],input=data,capture_output=True,check=True,timeout=120)
    if not r.stdout:raise RuntimeError("MP3 encoding failed")
    return r.stdout

def save(req,output):
    output=pathlib.Path(output)
    if output.suffix.lower() not in (".wav",".mp3"):raise ValueError("Output must be .wav or .mp3")
    data=generate(req)
    if output.suffix.lower()==".mp3":data=encode_mp3(data)
    # Exclusive creation prevents accidental overwriting of agent files.
    with output.open("xb") as f:f.write(data)
    return {"path":str(output.resolve()),"bytes":len(data)}

def serve(port,token):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def authorized(self):
            return hmac.compare_digest(self.headers.get("Authorization",""),"Bearer "+token) and self.headers.get("Host")==f"127.0.0.1:{port}" and not self.headers.get("Origin")
        def respond(self,status,data,mime="application/json"):
            self.send_response(status);self.send_header("Content-Type",mime);self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(data)
        def do_GET(self):
            if not self.authorized():return self.respond(403,b'{}')
            if self.path!="/v1/models":return self.respond(404,b'{}')
            self.respond(200,json.dumps(catalog()).encode())
        def do_POST(self):
            if not self.authorized():return self.respond(403,b'{}')
            if self.path!="/v1/audio/speech":return self.respond(404,b'{}')
            try:
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=65536:raise ValueError("Invalid body length")
                req=json.loads(self.rfile.read(n))
                if req.get("reference") or req.get("model","fast")!="fast":raise ValueError("Studio is available via CLI/MCP only")
                fmt=req.get("format","wav")
                if fmt not in ("wav","mp3"):raise ValueError("Unknown format")
                data=generate(req)
                self.respond(200,encode_mp3(data) if fmt=="mp3" else data,"audio/mpeg" if fmt=="mp3" else "audio/wav")
            except Exception as e:self.respond(400,json.dumps({"error":str(e)}).encode())
    server=ThreadingHTTPServer(("127.0.0.1",port),Handler)
    print(f"Listening on 127.0.0.1:{port}",file=sys.stderr)
    server.serve_forever()

SCHEMA={"type":"object","properties":{"text":{"type":"string"},"output":{"type":"string"},"model":{"enum":["fast","studio"]},"voice":{"type":"string"},"reference":{"type":"string"},"consent":{"type":"boolean"},"speed":{"type":"number"},"emotion":{"type":"number"},"device":{"enum":["auto","cpu","cuda"]}},"required":["text","output"]}
def mcp():
    for line in sys.stdin:
        try:
            msg=json.loads(line); method=msg.get("method"); params=msg.get("params",{}); ident=msg.get("id")
            if ident is None:continue
            if method=="initialize":result={"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":"neveshta-voice","version":"0.1.0"}}
            elif method=="ping":result={}
            elif method=="tools/list":result={"tools":[{"name":"list_models","description":"List local speech models","inputSchema":{"type":"object"}},{"name":"generate_speech","description":"Generate a local WAV or MP3 file; Studio defaults to the built-in voice. The persian-mana and persian-parisa voices use Fast synthetic prompts. A custom WAV requires consent","inputSchema":SCHEMA},{"name":"transcribe_audio","description":"Transcribe a local PCM WAV in Persian","inputSchema":{"type":"object","properties":{"path":{"type":"string"}},"required":["path"]}}]}
            elif method=="tools/call":
                args=params.get("arguments",{})
                try:
                    if params["name"]=="list_models":value=catalog()
                    elif params["name"]=="generate_speech":value=save(args,args["output"])
                    elif params["name"]=="transcribe_audio":
                        from asr import transcribe
                        value=transcribe(args["path"])
                    else:raise ValueError("Unknown tool")
                    result={"content":[{"type":"text","text":json.dumps(value,ensure_ascii=False)}]}
                except Exception as e:result={"isError":True,"content":[{"type":"text","text":str(e)}]}
            else:
                print(json.dumps({"jsonrpc":"2.0","id":ident,"error":{"code":-32601,"message":"Method not found"}}),flush=True);continue
            print(json.dumps({"jsonrpc":"2.0","id":ident,"result":result}),flush=True)
        except Exception as e:print(str(e),file=sys.stderr)

def main():
    parser=argparse.ArgumentParser()
    sub=parser.add_subparsers(dest="cmd",required=True)
    install=sub.add_parser("install");install.add_argument("model",choices=["fast","studio"])
    sub.add_parser("models");sub.add_parser("mcp")
    asr=sub.add_parser("transcribe");asr.add_argument("--input",required=True)
    api=sub.add_parser("serve");api.add_argument("--port",type=int,default=8765)
    tts=sub.add_parser("tts");tts.add_argument("--text");tts.add_argument("--text-file");tts.add_argument("--output",required=True);tts.add_argument("--model",choices=["fast","studio"],default="fast");tts.add_argument("--voice",default="mana");tts.add_argument("--reference");tts.add_argument("--consent",action="store_true");tts.add_argument("--speed",type=float,default=1);tts.add_argument("--pitch",type=float,default=0);tts.add_argument("--emotion",type=float,default=.55);tts.add_argument("--device",default="auto")
    args=parser.parse_args()
    if args.cmd=="install":(engine.install_fast if args.model=="fast" else engine.install_studio)()
    elif args.cmd=="models":print(json.dumps(catalog()))
    elif args.cmd=="mcp":mcp()
    elif args.cmd=="transcribe":
        from asr import transcribe
        print(json.dumps(transcribe(args.input),ensure_ascii=True))
    elif args.cmd=="serve":
        token=os.environ.get("NEVESHTA_API_TOKEN","")
        if len(token)<32:parser.error("Set NEVESHTA_API_TOKEN to a random secret (at least 32 characters)")
        serve(args.port,token)
    else:
        if bool(args.text)==bool(args.text_file):parser.error("Supply exactly one of --text and --text-file")
        req=vars(args)
        if args.text_file:req["text"]=pathlib.Path(args.text_file).read_text(encoding="utf-8-sig")
        print(json.dumps(save(req,args.output),ensure_ascii=True))
if __name__=="__main__":
    if hasattr(sys.stderr,"reconfigure"):sys.stderr.reconfigure(errors="backslashreplace")
    try:main()
    except Exception as e:print(str(e),file=sys.stderr);sys.exit(1)
