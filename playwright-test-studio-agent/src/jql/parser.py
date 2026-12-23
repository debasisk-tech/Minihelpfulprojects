"""JQL-style query parser and evaluator for filtering the 60-test catalog."""
from __future__ import annotations

import re
from typing import Iterable

from src.jql.catalog import TEST_CATALOG, TestCaseMeta

ALLOWED_FIELDS = {"id", "suite", "outcome", "user", "priority", "tag", "tags", "title", "nodeid"}

_TOKEN_SPEC = [
    ("LPAREN", r"\("),
    ("RPAREN", r"\)"),
    ("COMMA", r","),
    ("NEQ", r"!="),
    ("EQ", r"="),
    ("TILDE", r"~"),
    ("STRING", r'"[^"]*"|\'[^\']*\''),
    ("WORD", r"[A-Za-z0-9_.\-]+"),
    ("WS", r"\s+"),
]
_TOKEN_RE = re.compile("|".join(f"(?P<{name}>{pat})" for name, pat in _TOKEN_SPEC))


class JQLSyntaxError(ValueError):
    """Raised when a JQL filter expression is invalid."""


def _tokenize(query: str) -> list[tuple[str, str]]:
    tokens: list[tuple[str, str]] = []
    pos = 0
    while pos < len(query):
        m = _TOKEN_RE.match(query, pos)
        if not m:
            raise JQLSyntaxError(f"Unexpected character at position {pos}: {query[pos:]!r}")
        kind = m.lastgroup or ""
        val = m.group(kind)
        pos = m.end()
        if kind == "WS":
            continue
        if kind == "STRING":
            val = val[1:-1]
        tokens.append((kind, val))
    return tokens


class _Parser:
    def __init__(self, tokens: list[tuple[str, str]]) -> None:
        self.tokens = tokens
        self.i = 0

    def peek(self) -> tuple[str, str] | None:
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def consume(self) -> tuple[str, str]:
        tok = self.tokens[self.i]
        self.i += 1
        return tok

    def parse_or(self):
        left = self.parse_and()
        while (tok := self.peek()) and tok[0] == "WORD" and tok[1].upper() == "OR":
            self.consume()
            right = self.parse_and()
            left = ("OR", left, right)
        return left

    def parse_and(self):
        left = self.parse_not()
        while (tok := self.peek()) and tok[0] == "WORD" and tok[1].upper() == "AND":
            self.consume()
            right = self.parse_not()
            left = ("AND", left, right)
        return left

    def parse_not(self):
        if (tok := self.peek()) and tok[0] == "WORD" and tok[1].upper() == "NOT":
            self.consume()
            return ("NOT", self.parse_not())
        return self.parse_primary()

    def parse_primary(self):
        tok = self.peek()
        if not tok:
            raise JQLSyntaxError("Unexpected end of JQL query.")
        if tok[0] == "LPAREN":
            self.consume()
            expr = self.parse_or()
            nxt = self.peek()
            if not nxt or nxt[0] != "RPAREN":
                raise JQLSyntaxError("Missing closing ')'.")
            self.consume()
            return expr
        return self.parse_comparison()

    def parse_comparison(self):
        ftok = self.peek()
        if not ftok or ftok[0] != "WORD":
            raise JQLSyntaxError(f"Expected field name, got {ftok!r}")
        field = self.consume()[1].lower()
        if field not in ALLOWED_FIELDS:
            raise JQLSyntaxError(f"Unknown field '{field}'. Allowed: {', '.join(sorted(ALLOWED_FIELDS))}")

        op_tok = self.peek()
        if not op_tok:
            raise JQLSyntaxError(f"Expected operator after field '{field}'.")

        if op_tok[0] in ("EQ", "NEQ", "TILDE"):
            op = self.consume()[0]
            vtok = self.peek()
            if not vtok or vtok[0] not in ("WORD", "STRING"):
                raise JQLSyntaxError(f"Expected value after '{field}'.")
            val = self.consume()[1]
            return ("CMP", field, op, val)

        if op_tok[0] == "WORD" and op_tok[1].upper() == "NOT":
            self.consume()
            nxt = self.peek()
            if not nxt or nxt[0] != "WORD" or nxt[1].upper() != "IN":
                raise JQLSyntaxError("Expected 'IN' after 'NOT'.")
            self.consume()
            return ("NOT", ("IN", field, self._parse_list()))

        if op_tok[0] == "WORD" and op_tok[1].upper() == "IN":
            self.consume()
            return ("IN", field, self._parse_list())

        raise JQLSyntaxError(f"Unsupported operator '{op_tok[1]}' for field '{field}'.")

    def _parse_list(self) -> list[str]:
        if not self.peek() or self.peek()[0] != "LPAREN":
            raise JQLSyntaxError("Expected '(' after IN.")
        self.consume()
        vals: list[str] = []
        while True:
            tok = self.peek()
            if not tok or tok[0] not in ("WORD", "STRING"):
                raise JQLSyntaxError("Expected value inside IN (...).")
            vals.append(self.consume()[1])
            nxt = self.peek()
            if nxt and nxt[0] == "COMMA":
                self.consume()
                continue
            if nxt and nxt[0] == "RPAREN":
                self.consume()
                break
            raise JQLSyntaxError("Expected ',' or ')' inside IN (...).")
        return vals


def _eval_node(node, tc: TestCaseMeta) -> bool:
    kind = node[0]
    if kind == "AND":
        return _eval_node(node[1], tc) and _eval_node(node[2], tc)
    if kind == "OR":
        return _eval_node(node[1], tc) or _eval_node(node[2], tc)
    if kind == "NOT":
        return not _eval_node(node[1], tc)

    field = node[1]
    raw_field = getattr(tc, "tags" if field == "tag" else field)
    if isinstance(raw_field, tuple):
        values = [v.lower() for v in raw_field]
        if kind == "IN":
            targets = {v.lower() for v in node[2]}
            return any(v in targets for v in values)
        op, target = node[2], node[3].lower()
        if op == "EQ":
            return target in values
        if op == "NEQ":
            return target not in values
        return any(target in v for v in values)

    fval = str(raw_field).lower()
    if kind == "IN":
        return fval in {v.lower() for v in node[2]}
    op, target = node[2], node[3].lower()
    if op == "EQ":
        return fval == target
    if op == "NEQ":
        return fval != target
    return target in fval


def filter_catalog(query: str, catalog: Iterable[TestCaseMeta] = TEST_CATALOG) -> list[TestCaseMeta]:
    """Filter test cases using a JQL expression. Empty query returns the full catalog."""
    cleaned = query.strip()
    items = list(catalog)
    if not cleaned:
        return items
    tokens = _tokenize(cleaned)
    parser = _Parser(tokens)
    ast = parser.parse_or()
    if parser.peek() is not None:
        raise JQLSyntaxError(f"Unexpected trailing token: {parser.peek()[1]!r}")
    return [tc for tc in items if _eval_node(ast, tc)]
