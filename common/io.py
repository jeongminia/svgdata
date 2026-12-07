"""jsonl 읽기와 지시문 꺼내기."""
import json, re


def jsonl(path):
    with open(path) as f:
        return [json.loads(l) for l in f]


def instruction_of(text):
    m = re.search(r"Instruction:\s*(.*)", text.replace("<image>", ""), re.S)
    return (m.group(1) if m else text).strip()
