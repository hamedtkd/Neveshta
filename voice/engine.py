"""Offline speech engines; explicit installation, no inference-time downloads."""
import os, hashlib, urllib.request, re, unicodedata, pathlib, tempfile

ROOT = pathlib.Path(os.environ.get("LOCALAPPDATA", pathlib.Path.home()/".local/share")) / "NeveshtaVoice" / "models"
AVA_REV = "188fd27c7df8a3672f06ccc172885916256b87e6"
AVA = "https://raw.githubusercontent.com/mallahyari/tiny-ava/" + AVA_REV + "/demo/assets/"
ASSETS = {
    "tiny-ava-v2.onnx": ("tiny-ava-v2.onnx", "ae801508cd75ae8dae44c186a0c5c0af0f394e77"),
    "g2p_encoder.onnx": ("g2p/g2p_encoder.onnx", "4552ee4941dd67ff3e4adb26e5c47787cd947b21"),
    "g2p_decoder.onnx": ("g2p/g2p_decoder.onnx", "29d7ef2f6c8ca944d9ad655625e1d194a3b757a2"),
    "lexicon_en.tsv": ("lexicon_en.tsv", "7d74d35e416140428fcab093aa37a43b0279548d"),
}
STUDIO_REPO = "ramin-mahmoodi/Chatterbox-Persian-Expressive"
STUDIO_REV = "036bc77f73899e38a068c011ab554ae4b073e77b"
SYMBOLS = "<pad> <bos> <eos> <sp> <unk> , . ? ! ; : \" ' ( ) — … p b t d k ɡ f v θ ð s z ʃ ʒ h m n ŋ l ɹ j w tʃ dʒ ɾ ʔ q x r ə ɐ ɚ ᵻ ɪ i iː ɛ æ ʌ ɑː ɔ ɔː ʊ uː ɜː eɪ aɪ ɔɪ oʊ aʊ iə oː ɑːɹ ɔːɹ oːɹ ɪɹ ɛɹ ʊɹ aɪɚ aɪə əl n̩ a e o u ɑ".split()
IDS = {s:i for i,s in enumerate(SYMBOLS)}
PHONES = set(SYMBOLS[17:])
VOWELS = set(SYMBOLS[46:])
PUNCT = set(SYMBOLS[5:17])
MAP = dict(zip("aAeoiupbtdkgq?fvszSZ;x hCjmnlry".replace(" ",""),"a ɑ e o i u p b t d k ɡ q ʔ f v s z ʃ ʒ ʒ x h tʃ dʒ m n l r j".split()))
VOICES = {"mana":2,"parisa":0,"maya":3}

def git_blob_hash(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()

def install_fast():
    ROOT.mkdir(parents=True,exist_ok=True)
    for name,(path,digest) in ASSETS.items():
        dest=ROOT/name
        if dest.exists() and git_blob_hash(dest.read_bytes())==digest:
            continue
        with urllib.request.urlopen(AVA+path,timeout=120) as response:
            data=response.read(45_000_001)
        if git_blob_hash(data)!=digest:
            raise RuntimeError("Asset integrity check failed: "+name)
        with tempfile.NamedTemporaryFile(dir=ROOT,delete=False) as temp:
            temp.write(data)
        os.replace(temp.name,dest)

def install_studio():
    from huggingface_hub import hf_hub_download
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    hf_hub_download(STUDIO_REPO,"t3_fa_expressive.safetensors",revision=STUDIO_REV)
    ChatterboxMultilingualTTS.from_pretrained(device="cpu")

def normalize(text):
    text=unicodedata.normalize("NFC",text).translate(str.maketrans("يىكة،؟؛«»","ییکه,?;\"\"")).strip()
    # Read numbers rather than dropping digits in the English lexicon path.
    def spoken(m):
        from num2fawords import words
        return words(int(m.group()))
    return re.sub(r"\d+",spoken,text)

def chunks(text,limit=120):
    result=[]
    for part in re.split(r"(?<=[.!?؟؛،;])\s+|\n+",normalize(text)):
        words=part.split(); buf=""
        for word in words:
            if len(word)>limit:
                raise ValueError("A word exceeds the supported chunk length")
            if buf and len(buf)+len(word)+1>limit:
                result.append(buf);buf=""
            buf=(buf+" "+word).strip()
        if buf:result.append(buf)
    return result

def fa_units(repr1):
    for word in repr1.split():
        stem,sep,ez=word.rpartition("-")
        if not sep or ez not in ("e","ye"):
            stem,ez=word,""
        stem=stem.replace("-","").replace("zh","Z")
        if stem.startswith("?") and len(stem)>1 and stem[1] in "aAeoiu":stem=stem[1:]
        phones=[(MAP[c],0) for c in stem if c in MAP]
        for j in range(len(phones)-1,-1,-1):
            if phones[j][0] in VOWELS:
                phones[j]=(phones[j][0],1);break
        phones.extend((MAP[c],2 if MAP[c] in VOWELS else 0) for c in ez if c in MAP)
        if phones:yield phones

class Fast:
    def __init__(self):
        import numpy as np
        import onnxruntime as ort
        self.np=np
        options=ort.SessionOptions(); options.intra_op_num_threads=4
        sess=lambda name:ort.InferenceSession(str(ROOT/name),sess_options=options,providers=["CPUExecutionProvider"])
        self.enc=sess("g2p_encoder.onnx");self.dec=sess("g2p_decoder.onnx");self.tts=sess("tiny-ava-v2.onnx")
        self.lex=dict(line.strip().split("\t",1) for line in (ROOT/"lexicon_en.tsv").open(encoding="utf-8") if "\t" in line)
    def g2p(self,text):
        np=self.np
        ids=np.array([[b+3 for b in text.encode("utf-8")]+[1]],dtype=np.int64)
        mask=np.ones_like(ids)
        hidden=self.enc.run(["encoder_hidden_states"],{"input_ids":ids,"attention_mask":mask})[0]
        out=[0]
        for _ in range(256):
            logits=self.dec.run(["logits"],{"decoder_input_ids":np.array([out],dtype=np.int64),"encoder_hidden_states":hidden,"encoder_attention_mask":mask})[0]
            token=int(logits[0,-1].argmax())
            if token==1:break
            out.append(token)
        else:raise RuntimeError("Phoneme decoder exceeded limit")
        return bytes(i-3 for i in out if 3<=i<=258).decode("utf-8",errors="replace")
    def phonemes(self,text):
        units=[("<bos>",0)]
        for piece in re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?|[^A-Za-z\s,.!?;:\"()—…]+(?: +[^A-Za-z\s,.!?;:\"()—…]+)*|[,.!?;:\"()—…]",text):
            if piece in PUNCT:units.append((piece,0));continue
            if re.fullmatch(r"[A-Za-z]+(?:'[A-Za-z]+)?",piece):
                raw=self.lex.get(piece.lower())
                if not raw: raise ValueError("Unknown English pronunciation: "+piece)
                words=[[(p.lstrip("ˈˌ"),1 if p.startswith("ˈ") else 2 if p.startswith("ˌ") else 0) for p in raw.split()]]
            else:words=fa_units(self.g2p(piece))
            for word in words:
                if units[-1][0] in PHONES:units.append(("<sp>",0))
                units.extend((p,s) for p,s in word if p in PHONES)
        if not any(p in PHONES for p,_ in units):raise ValueError("No pronounceable text")
        units.append(("<eos>",0))
        return [IDS[p] for p,_ in units],[s for _,s in units]
    def synth(self,text,voice,speed,pitch,emotion):
        np=self.np
        ids,stress=self.phonemes(text)
        i=lambda x:np.asarray(x,dtype=np.int64)
        f=lambda x:np.asarray(x,dtype=np.float32)
        return self.tts.run(["audio"],{"tokens":i([ids]),"stress":i([stress]),"voice":i([VOICES[voice]]),"speed":f([speed]),"pitch_shift":f([pitch]),"pitch_range":f([1.05])})[0].reshape(-1)

class Studio:
    def __init__(self,device):
        os.environ["HF_HUB_OFFLINE"]="1"
        import torch
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        from safetensors.torch import load_file
        from huggingface_hub import hf_hub_download
        if device=="auto":device="cuda" if torch.cuda.is_available() else "cpu"
        self.model=ChatterboxMultilingualTTS.from_pretrained(device=device)
        path=hf_hub_download(STUDIO_REPO,"t3_fa_expressive.safetensors",revision=STUDIO_REV,local_files_only=True)
        self.model.t3.load_state_dict(load_file(path,device="cpu"),strict=True)
        self.model.t3.eval()
        self.builtin = self.model.conds
    def synth(self,text,reference,speed,pitch,emotion):
        if speed!=1 or pitch!=0:raise ValueError("Studio supports emotion, not speed or pitch adjustment")
        if reference is None and self.builtin is None:
            raise RuntimeError("Missing Chatterbox default voice (conds.pt). Run Studio setup.")
        # Chatterbox replaces its conditioning when given a WAV. Never let a
        # subsequent request in the same MCP process inherit a custom voice.
        self.model.conds = self.builtin
        try:
            return self.model.generate(text,language_id=None,audio_prompt_path=reference,exaggeration=emotion,cfg_weight=.5,temperature=.6,repetition_penalty=1.6).detach().cpu().numpy().reshape(-1)
        finally:
            self.model.conds = self.builtin
