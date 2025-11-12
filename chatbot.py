#!/usr/bin/env python3
import tkinter as tk
from tkinter import scrolledtext, filedialog, messagebox
import re
from datetime import datetime
import ast
import operator as op

_ALLOWED_OPERATORS = {
    ast.Add: op.add,
    ast.Sub: op.sub,
    ast.Mult: op.mul,
    ast.Div: op.truediv,
    ast.Pow: op.pow,
    ast.USub: op.neg,
    ast.Mod: op.mod,
}

def safe_eval(expr: str):
    def _eval(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        elif isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_OPERATORS:
            return _ALLOWED_OPERATORS[type(node.op)](_eval(node.operand))
        elif isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_OPERATORS:
            return _ALLOWED_OPERATORS[type(node.op)](_eval(node.left), _eval(node.right))
        else:
            raise ValueError("Unsupported expression")
    try:
        node = ast.parse(expr, mode="eval").body
        return _eval(node)
    except Exception as e:
        raise ValueError("Invalid arithmetic expression") from e

_reflections = {
    r"\bI\b": "you",
    r"\bme\b": "you",
    r"\bmy\b": "your",
    r"\bam\b": "are",
    r"\bI'm\b": "you're",
    r"\bmine\b": "yours",
    r"\byou\b": "I",
    r"\byour\b": "my",
    r"\byours\b": "mine",
    r"\bare\b": "am",
    r"\byou're\b": "I'm",
}

def reflect(fragment: str) -> str:
    result = fragment
    for pat, repl in _reflections.items():
        result = re.sub(pat, repl, result, flags=re.IGNORECASE)
    return result

class RuleBasedBot:
    def __init__(self, name="Bot"):
        self.name = name
        self.memory = {}
        self._compile_rules()

    def _compile_rules(self):
        self.rules = [
            (re.compile(r"\b(hi|hello|hey|good (morning|afternoon|evening))\b", re.I),
             lambda m, bot: "Hello! How can I help you today?"),
            (re.compile(r"\b(bye|goodbye|see you|farewell)\b", re.I),
             lambda m, bot: "Goodbye! Have a great day."),
            (re.compile(r"\bmy name is ([A-Za-z][A-Za-z0-9_\- ]{0,30})\b", re.I),
             self._handle_set_name),
            (re.compile(r"\b(what is your name|who are you)\b", re.I),
             lambda m, bot: f"I'm {bot.name}, a rule-based assistant."),
            (re.compile(r"\b(do you remember my name|what is my name)\b", re.I),
             self._handle_get_name),
            (re.compile(r"\b(what time is it|current time|time now)\b", re.I),
             lambda m, bot: datetime.utcnow().strftime("UTC time: %Y-%m-%d %H:%M:%S")),
            (re.compile(r"\b(what(?:'s| is) the date|current date|today(?:'s)? date)\b", re.I),
             lambda m, bot: datetime.utcnow().strftime("%Y-%m-%d")),
            (re.compile(r"([-+]?\d+(\.\d+)?\s*[\+\-\*/%\^]\s*[-+]?\d+(\.\d+)?)"),
             self._handle_arithmetic),
            (re.compile(r"\bI feel (.+)", re.I),
             lambda m, bot: f"Why do you feel {reflect(m.group(1))}?"),
            (re.compile(r"\bI (?:need|want) (.+)", re.I),
             lambda m, bot: f"Why do you want {reflect(m.group(1))}?"),
            (re.compile(r"\b(you|your)\b.*\?$", re.I),
             lambda m, bot: "Why do you ask about me?"),
            (re.compile(r"\b(how are you|how do you do)\b", re.I),
             lambda m, bot: "I'm a program — deterministic and ready to help."),
            (re.compile(r"^(.*)$", re.S),
             lambda m, bot: f'You said: "{m.group(1).strip()}". I respond deterministically to the first matched rule.'),
        ]

    def _handle_set_name(self, match, bot):
        name = match.group(1).strip()
        self.memory["user_name"] = name
        return f"Nice to meet you, {name}. I'll remember that."

    def _handle_get_name(self, match, bot):
        name = self.memory.get("user_name")
        return f"Your name is {name}." if name else "I don't know your name yet. You can tell me: 'My name is ...'."

    def _handle_arithmetic(self, match, bot):
        expr_raw = match.group(1)
        expr = expr_raw.replace("^", "**")
        try:
            result = safe_eval(expr)
            return f"The result of {expr_raw} is {result}."
        except ValueError:
            return "I couldn't evaluate that expression. Please give a simple arithmetic expression."

    def respond(self, text: str) -> str:
        text = text.strip()
        if not text:
            return "Please say something."
        for pattern, handler in self.rules:
            m = pattern.search(text)
            if m:
                return handler(m, self) if callable(handler) else handler.format(*m.groups())
        return "I have nothing to say."

class ChatApp:
    def __init__(self, root, bot: RuleBasedBot):
        self.root = root
        self.bot = bot
        self.root.title("Rule-Based Chatbox (Tkinter + regex)")
        self._build_ui()

    def _build_ui(self):
        self.chat_area = scrolledtext.ScrolledText(self.root, wrap=tk.WORD, state="disabled", width=80, height=20)
        self.chat_area.grid(row=0, column=0, columnspan=3, padx=8, pady=8, sticky="nsew")
        self.chat_area.tag_config("user", foreground="blue")
        self.chat_area.tag_config("bot", foreground="green")
        self.entry_var = tk.StringVar()
        self.entry = tk.Entry(self.root, textvariable=self.entry_var, width=60)
        self.entry.grid(row=1, column=0, padx=8, pady=8, sticky="ew")
        self.entry.bind("<Return>", self._on_send)
        tk.Button(self.root, text="Send", command=self._on_send).grid(row=1, column=1, padx=4, pady=8)
        tk.Button(self.root, text="Clear", command=self._clear_chat).grid(row=1, column=2, padx=4, pady=8)
        self.prompts = ["Hi","My name is Alice","What is your name?","Do you remember my name?","What time is it?","What is 12 + 5?","I feel sad","Bye"]
        self.prompt_box = tk.Listbox(self.root, height=6, exportselection=False)
        for p in self.prompts:
            self.prompt_box.insert(tk.END, p)
        self.prompt_box.grid(row=2, column=0, columnspan=2, padx=8, pady=(0, 8), sticky="ew")
        self.prompt_box.bind("<<ListboxSelect>>", self._on_prompt_select)
        tk.Button(self.root, text="Save Chat", command=self._save_chat).grid(row=2, column=2, padx=4, pady=(0, 8), sticky="ew")
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
        self._insert_bot("Hello — I'm a deterministic rule-based bot. Try typing something or pick a quick prompt.")

    def _insert_user(self, text: str):
        self.chat_area.configure(state="normal")
        self.chat_area.insert(tk.END, "You: " + text + "\n", "user")
        self.chat_area.configure(state="disabled")
        self.chat_area.see(tk.END)

    def _insert_bot(self, text: str):
        self.chat_area.configure(state="normal")
        tstamp = datetime.utcnow().strftime("%H:%M:%S UTC")
        self.chat_area.insert(tk.END, f"{self.bot.name} ({tstamp}): {text}\n", "bot")
        self.chat_area.configure(state="disabled")
        self.chat_area.see(tk.END)

    def _on_send(self, event=None):
        user_text = self.entry_var.get().strip()
        if not user_text:
            return
        self._insert_user(user_text)
        self.entry_var.set("")
        response = self.bot.respond(user_text)
        self._insert_bot(response)

    def _on_prompt_select(self, event):
        sel = event.widget.curselection()
        if sel:
            self.entry_var.set(event.widget.get(sel[0]))
            self._on_send()

    def _clear_chat(self):
        if messagebox.askyesno("Clear chat", "Clear the chat history?"):
            self.chat_area.configure(state="normal")
            self.chat_area.delete(1.0, tk.END)
            self.chat_area.configure(state="disabled")
            self._insert_bot("Chat cleared. I'm still here.")

    def _save_chat(self):
        data = self.chat_area.get(1.0, tk.END).strip()
        if not data:
            messagebox.showinfo("Save chat", "There's no chat to save.")
            return
        fname = filedialog.asksaveasfilename(title="Save chat", defaultextension=".txt",
                                             filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if fname:
            try:
                with open(fname, "w", encoding="utf-8") as f:
                    f.write(data)
                messagebox.showinfo("Save chat", f"Chat saved to {fname}")
            except Exception as e:
                messagebox.showerror("Save chat", f"Failed to save chat: {e}")

def main():
    root = tk.Tk()
    bot = RuleBasedBot(name="RuleBot")
    ChatApp(root, bot)
    root.mainloop()

if __name__ == "__main__":
    main()
