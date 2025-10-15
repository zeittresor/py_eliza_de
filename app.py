
import argparse, json, os, pathlib, random, re, threading, traceback, time, datetime, platform
import tkinter as tk
from tkinter import ttk

from rule_engine import RuleEngine
from nlp_backend import NLPBackend, MODELS_DIR

#source: https://github.com/zeittresor/py_eliza_de

APP_NAME = "ELIZA-DE (offline) v2.7.0"
BASE_DIR = pathlib.Path(__file__).resolve().parent
RULES_DIR = BASE_DIR / "rules"
SYN_PATH = BASE_DIR / "synonyms.json"
CHATS_DIR = BASE_DIR / "chats"
LOGS_DIR = BASE_DIR / "Logs"
LOG_PATH = LOGS_DIR / "eliza_error.log"
CHATS_DIR.mkdir(exist_ok=True); LOGS_DIR.mkdir(exist_ok=True)

CANDIDATE_MODELS = ["Qwen/Qwen2.5-1.5B-Instruct", "microsoft/Phi-3.5-mini-instruct"]
OFFLINE_LABEL = "Eliza DE (Offline)"

TOPICS = {
    "Allgemein": "allgemein",
    "Psychologie": "psychologie",
    "Technik-Support": "technik",
    "Gesundheit": "gesundheit",
    "Reisen": "reisen",
}

def safe_load_json(p: pathlib.Path, default):
    try: return json.loads(p.read_text(encoding="utf-8"))
    except Exception: return default

def apply_synonyms(text: str, synonyms: dict, prob: float = 0.2) -> str:
    parts = re.findall(r"\w+|\W+", text, flags=re.UNICODE)
    for i, w in enumerate(parts):
        if w in synonyms and random.random() < prob:
            parts[i] = random.choice(synonyms[w])
    return "".join(parts)

def model_is_local(model_id: str) -> bool:
    try:
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        from transformers import AutoTokenizer, AutoModelForCausalLM
        AutoTokenizer.from_pretrained(model_id, local_files_only=True, cache_dir=str(MODELS_DIR))
        AutoModelForCausalLM.from_pretrained(model_id, local_files_only=True, cache_dir=str(MODELS_DIR))
        return True
    except Exception:
        return False
    finally:
        if "TRANSFORMERS_OFFLINE" in os.environ: del os.environ["TRANSFORMERS_OFFLINE"]

def detect_local_models(candidates):
    return [mid for mid in candidates if model_is_local(mid)]

class SimpleTTS:
    def __init__(self):
        self.ok = False
        self._lock = threading.RLock()
        self._engine = None
        try:
            import pyttsx3  # noqa: F401
            self.ok = True
        except Exception as e:
            self._log("TTS init failed: {}".format(e)); self.ok = False

    def _log(self, msg):
        try:
            with open(LOG_PATH, "a", encoding="utf-8") as f:
                f.write("[{}] [TTS] {}\n".format(datetime.datetime.now().isoformat(), msg))
        except Exception:
            pass

    def _new_engine(self):
        import pyttsx3
        drv = 'sapi5' if platform.system().lower().startswith('win') else None
        eng = pyttsx3.init(driverName=drv) if drv else pyttsx3.init()
        try:
            rate = eng.getProperty('rate') or 180
            try: rate = int(rate)
            except: rate = 180
            eng.setProperty('rate', min(210, max(140, rate)))
        except Exception: pass
        return eng

    def stop(self):
        if not self.ok: return
        with self._lock:
            try:
                if self._engine is not None:
                    self._engine.stop()
            except Exception as e:
                self._log("stop error: {}".format(e))
            self._engine = None

    def speak(self, text: str):
        if not (self.ok and text): return
        def run():
            with self._lock:
                try:
                    if self._engine is not None:
                        self._engine.stop()
                except Exception: pass
                self._engine = self._new_engine()
                eng = self._engine
            try:
                self._log("say: {!r}".format(text[:100]))
                eng.say(text); eng.runAndWait()
            except Exception as e:
                self._log("speak error: {}".format(e))
            finally:
                with self._lock:
                    try:
                        eng.stop()
                    except Exception: pass
                    if self._engine is eng:
                        self._engine = None
        threading.Thread(target=run, daemon=True).start()

class RuleEngineWrapper:
    def __init__(self):
        self.rule_engine = RuleEngine(RULES_DIR)
        self.synonyms = safe_load_json(SYN_PATH, {})

    def respond(self, user_text: str, topic_key: str) -> str:
        resp = self.rule_engine.respond(user_text, topic_key)
        if not resp.endswith(('.', '!', '?')):
            resp += "."
        return apply_synonyms(resp, self.synonyms, prob=0.18)

class ChatEngine:
    def __init__(self, preferred_model: str | None = None):
        self.rules = RuleEngineWrapper()
        self.preferred_model = preferred_model
        self.nlp = NLPBackend(model_hint=preferred_model)
        self.use_nlp = self.nlp.is_available()

    def set_model(self, model_id: str | None):
        self.preferred_model = model_id
        if model_id is None:
            self.use_nlp = False; return
        self.nlp = NLPBackend(model_hint=model_id)
        self.use_nlp = self.nlp.is_available()

    def get_response(self, user_text: str, topic_label: str) -> str:
        topic_key = TOPICS.get(topic_label, "allgemein")
        user_text = (user_text or "").strip()
        if not user_text:
            return random.choice(["Ich höre zu.", "Magst du etwas erzählen?", "Woran denkst du gerade?"])
        if self.use_nlp and self.nlp.is_available():
            try:
                ans = self.nlp.generate(topic_label, user_text, max_new_tokens=120).strip()
                if ans:
                    if not ans.endswith(('.', '!', '?')): ans += "."
                    return apply_synonyms(ans, safe_load_json(SYN_PATH, {}), prob=0.12)
            except Exception:
                pass
        return self.rules.respond(user_text, topic_key)

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME); self.geometry("900x600"); self.minsize(760, 520)
        local_models = detect_local_models(CANDIDATE_MODELS)
        self.local_models_display = [OFFLINE_LABEL] + local_models if local_models else [OFFLINE_LABEL]
        preferred = local_models[0] if local_models else None
        self.engine = ChatEngine(preferred_model=preferred)
        self.tts = SimpleTTS()
        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._start_new_transcript()
        if preferred:
            self._append("System", "Nutze Modell: {}".format(preferred))
        elif self.engine.use_nlp:
            self._append("System", "KI-Modul aktiv (automatische Wahl).")
        else:
            self._append("System", "{} – Regelmodus aktiv.".format(OFFLINE_LABEL))

    def _build_ui(self):
        top = ttk.Frame(self); top.pack(side=tk.TOP, fill=tk.X, padx=8, pady=6)
        ttk.Label(top, text="Thema:").grid(row=0, column=0, sticky="w")
        self.topic_var = tk.StringVar(value="Psychologie")
        ttk.Combobox(top, textvariable=self.topic_var, state="readonly", values=list(TOPICS.keys()), width=18).grid(row=0, column=1, padx=6)
        ttk.Label(top, text="Modell:").grid(row=0, column=2, sticky="w", padx=(12,0))
        first = self.engine.preferred_model if self.engine.preferred_model else self.local_models_display[0]
        self.model_var = tk.StringVar(value=first)
        self.model_combo = ttk.Combobox(top, textvariable=self.model_var, state="readonly", values=self.local_models_display, width=40)
        self.model_combo.grid(row=0, column=3, padx=6); self.model_combo.bind("<<ComboboxSelected>>", self._on_model_change)
        self.nlp_state_lbl = ttk.Label(top, text=("KI: aktiv" if self.engine.use_nlp else "KI: inaktiv"))
        self.nlp_state_lbl.grid(row=0, column=4, padx=(12,0))
        self.tts_var = tk.BooleanVar(value=True)  # default ON
        ttk.Checkbutton(top, text="Sprachausgabe", variable=self.tts_var, state=("normal" if self.tts.ok else "disabled")).grid(row=0, column=5, padx=12)

        mid = ttk.Frame(self); mid.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=8, pady=6)
        self.chat = tk.Text(mid, wrap="word", state="disabled")
        ys = ttk.Scrollbar(mid, command=self.chat.yview); self.chat.configure(yscrollcommand=ys.set)
        self.chat.pack(side=tk.LEFT, fill=tk.BOTH, expand=True); ys.pack(side=tk.RIGHT, fill=tk.Y)

        bottom = ttk.Frame(self); bottom.pack(side=tk.BOTTOM, fill=tk.X, padx=8, pady=6)
        self.entry = ttk.Entry(bottom); self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True); self.entry.bind("<Return>", self._on_send)
        ttk.Button(bottom, text="Senden", command=self._on_send).pack(side=tk.LEFT, padx=6)
        ttk.Button(bottom, text="Neuer Chat", command=self._on_new_chat).pack(side=tk.LEFT, padx=6)

        self._append("Bot", "Willkommen! Wähle ein Thema und schreibe deine Nachricht.")

    def _append(self, who, text):
        def do():
            self.chat.configure(state="normal")
            self.chat.insert("end", "{}: {}\n".format(who, text))
            self.chat.configure(state="disabled")
            self.chat.see("end")
            if who == "Bot" and getattr(self, "tts_var", None) and self.tts_var.get() and text:
                try: self.tts.stop()
                except Exception: pass
                try: self.tts.speak(text)
                except Exception: pass
        self.after(0, do)
        try: self._append_transcript(who, text)
        except Exception: pass

    def _on_model_change(self, event=None):
        sel = self.model_var.get()
        if sel == OFFLINE_LABEL:
            self.engine.set_model(None); self.engine.use_nlp = False
        else:
            self.engine.set_model(sel); self.engine.use_nlp = self.engine.nlp.is_available()
        state = "aktiv" if self.engine.use_nlp else "inaktiv"
        self.nlp_state_lbl.configure(text="KI: {}".format(state))
        self._append("System", "Modell gewechselt zu: {}".format(sel))

    def _on_send(self, event=None):
        msg = self.entry.get().strip()
        if not msg: return
        self.entry.delete(0, "end"); self._append("Du", msg)
        topic = self.topic_var.get()
        def run():
            ans = self.engine.get_response(msg, topic)
            self._append("Bot", ans)
        threading.Thread(target=run, daemon=True).start()

    def _start_new_transcript(self):
        ts = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        model = self.model_var.get().replace("/", "_").replace(" ", "_") if hasattr(self, "model_var") else "offline"
        self.transcript_path = CHATS_DIR / "chat_{}_{}.txt".format(ts, model)
        try:
            self.transcript_path.write_text("# {} – Transcript gestartet: {}\n".format(APP_NAME, ts), encoding="utf-8")
        except Exception: pass

    def _append_transcript(self, who, text):
        try:
            if not hasattr(self, "transcript_path") or self.transcript_path is None:
                self._start_new_transcript()
            with open(self.transcript_path, "a", encoding="utf-8") as f:
                f.write("{}: {}\n".format(who, text))
        except Exception: pass

    def _on_new_chat(self):
        self._append("System", "— Neuer Chat gestartet —")
        def do():
            self.chat.configure(state="normal"); self.chat.delete("1.0", "end"); self.chat.configure(state="disabled")
        self.after(0, do)
        self._start_new_transcript()
        self._append("Bot", "Neuer Dialog. Wähle ein Thema und schreibe deine Nachricht.")

    def _on_close(self):
        try:
            if getattr(self, "tts", None): self.tts.stop()
        except Exception: pass
        self.destroy()

def preload_models_and_exit():
    nlp = NLPBackend(model_hint=os.environ.get("ELIZA_DE_MODEL"))
    print("Vorab-Download:", "erfolgreich" if nlp.is_available() else "nicht verfügbar")
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preload", action="store_true")
    ap.add_argument("-log", "--log", dest="logfile", help="Log-Datei unter ./Logs/NAME.log")
    args = ap.parse_args()
    global LOG_PATH
    if getattr(args, "logfile", None):
        LOG_PATH = LOGS_DIR / args.logfile
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write("[{}] APP START\n".format(datetime.datetime.now().isoformat()))
    except Exception: pass
    if args.preload:
        raise SystemExit(preload_models_and_exit())
    App().mainloop()

if __name__ == "__main__":
    main()
