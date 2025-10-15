
import os, pathlib

MODELS_DIR = pathlib.Path(__file__).resolve().parent / "models"
MODELS_DIR.mkdir(exist_ok=True)
os.environ.setdefault("HF_HOME", str(MODELS_DIR))
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

class NLPBackend:
    def __init__(self, model_hint: str | None = None):
        self.available = False
        self.model = None
        self.tokenizer = None
        self.is_chat = False
        self.model_id = model_hint or os.environ.get("ELIZA_DE_MODEL") or "Qwen/Qwen2.5-1.5B-Instruct"
        self._init_model()

    def _init_model(self):
        try:
            from transformers import AutoTokenizer  # noqa: F401
        except Exception:
            self.available = False
            return

        if self._load(self.model_id, local_only=True):  # prefer cached
            return
        if self._load(self.model_id, local_only=False): # try online once
            return
        # fallback to Phi
        self.model_id = "microsoft/Phi-3.5-mini-instruct"
        if self._load(self.model_id, local_only=True):
            return
        self.available = False

    def _load(self, model_id, local_only=True):
        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer
            try:
                import torch
                has_cuda = torch.cuda.is_available()
                device = "cuda" if has_cuda else "cpu"
                if has_cuda:
                    try:
                        dtype = torch.bfloat16
                    except Exception:
                        dtype = torch.float16
                else:
                    dtype = torch.float32
            except Exception:
                torch = None
                has_cuda = False
                device = "cpu"
                dtype = None

            self.tokenizer = AutoTokenizer.from_pretrained(model_id, local_files_only=local_only, cache_dir=str(MODELS_DIR))
            if getattr(self.tokenizer, "pad_token_id", None) is None and getattr(self.tokenizer, "eos_token", None) is not None:
                self.tokenizer.pad_token = self.tokenizer.eos_token

            model_kwargs = dict(local_files_only=local_only, cache_dir=str(MODELS_DIR))
            if dtype is not None:
                model_kwargs["dtype"] = dtype
            self.model = AutoModelForCausalLM.from_pretrained(model_id, **model_kwargs)
            self.is_chat = hasattr(self.tokenizer, "apply_chat_template")

            try:
                if torch is not None:
                    self.model.to(device); self.model.eval()
                    if not has_cuda:
                        try:
                            torch.set_float32_matmul_precision("high")
                        except Exception:
                            pass
            except Exception:
                pass

            self.available = True
            return True
        except Exception:
            return False

    def is_available(self) -> bool:
        return self.available and self.model is not None and self.tokenizer is not None

    def generate(self, topic: str, prompt: str, max_new_tokens: int = 120) -> str:
        if not self.is_available():
            return ""
        try:
            import torch
            has_cuda = torch.cuda.is_available()
            device = "cuda" if has_cuda else "cpu"
        except Exception:
            torch = None
            has_cuda = False
            device = "cpu"

        max_new_tokens = min(max_new_tokens, 96)

        if self.is_chat and hasattr(self.tokenizer, "apply_chat_template"):
            messages = [
                {"role": "system", "content": f"Du bist ein hilfreicher deutschsprachiger Assistent. Thema: {topic}. Antworte knapp, konkret, freundlich."},
                {"role": "user", "content": prompt}
            ]
            text = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        else:
            text = f"Thema: {topic}\nNutzer: {prompt}\nAssistent:"

        inputs = self.tokenizer([text], return_tensors="pt" if torch else None)
        if not torch:
            return ""
        inputs = {k: v.to(device) for k, v in inputs.items()}
        eos_id = getattr(self.tokenizer, "eos_token_id", None)

        gen_kwargs = dict(
            max_new_tokens=max_new_tokens,
            min_new_tokens=16,
            do_sample=True, temperature=0.7, top_p=0.9,
            repetition_penalty=1.08,
            use_cache=True,
            eos_token_id=eos_id,
            pad_token_id=eos_id if eos_id is not None else None,
        )
        try:
            if has_cuda:
                try:
                    from torch.backends.cuda import sdp_kernel
                    ctx = sdp_kernel(enable_flash=True, enable_math=False, enable_mem_efficient=True)
                except Exception:
                    class _Dummy:
                        def __enter__(self): return self
                        def __exit__(self, *a): return False
                    ctx = _Dummy()
                with ctx:
                    with torch.autocast(device_type="cuda", dtype=(torch.bfloat16 if hasattr(torch, "bfloat16") else torch.float16)):
                        out = self.model.generate(**inputs, **gen_kwargs)
            else:
                out = self.model.generate(**inputs, **gen_kwargs)
            gen_ids = out[0][inputs['input_ids'].shape[1]:]
            gen = self.tokenizer.decode(gen_ids, skip_special_tokens=True).strip()
            if not gen:
                gen = "Ich denke nach. Kannst du deinen Punkt noch etwas präzisieren?"
            parts = [s.strip() for s in gen.split("\n") if s.strip()]
            return parts[0] if parts else gen
        except Exception:
            return ""
