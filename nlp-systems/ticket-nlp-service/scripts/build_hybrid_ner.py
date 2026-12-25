#!/usr/bin/env python3
import spacy

nlp = spacy.load("models/ner/model-best")
ruler = nlp.add_pipe("entity_ruler", before="ner")
PATTERNS = [
    {"label": "IP", "pattern": [{"TEXT": {"REGEX": r"^(?:\d{1,3}\.){3}\d{1,3}$"}}]},
    {
        "label": "ERROR_CODE",
        "pattern": [{"TEXT": {"REGEX": r"^E(?:CONNREFUSED|CONNRESET|TIMEDOUT|HOSTUNREACH|NOSPC|IO|ACCES|PIPE)$"}}],
    },
    {"label": "ERROR_CODE", "pattern": [{"TEXT": {"REGEX": r"^[A-Z]{2,5}-[0-9][0-9A-Z]{1,6}$"}}]},
]
assert PATTERNS, "add your patterns"
ruler.add_patterns(PATTERNS)
nlp.to_disk("models/ner-hybrid")
print("pipeline:", nlp.pipe_names, "| patterns:", len(ruler.patterns))
