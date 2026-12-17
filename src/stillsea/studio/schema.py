"""Offline validation of the closed subset emitted by scripts/schemas.py."""

import re
from functools import lru_cache
from ..paths import ROOT, read


@lru_cache
def schema(name):
    if name not in ("project", "scene", "direction", "music-response"):
        raise ValueError("Unknown local schema")
    return read(ROOT / "schemas" / (name + ".schema.json"))


def validate(x, s=None, path="project"):
    if s is None:
        s = schema("project")
    unknown = set(s) - set(
        "$schema $ref description default type anyOf oneOf required properties additionalProperties minimum maximum minProperties minItems maxItems items minLength pattern const enum".split()
    )
    if unknown:
        raise RuntimeError(f"Unsupported schema keywords {unknown}")
    if "$ref" in s:
        validate(x, schema(s["$ref"].removesuffix(".schema.json")), path)
    for kind in ("anyOf", "oneOf"):
        if kind in s:
            failures = []
            for option in s[kind]:
                try:
                    validate(x, option, path)
                except ValueError as e:
                    failures.append(str(e))
            n = len(s[kind]) - len(failures)
            if not n or (kind == "oneOf" and n != 1):
                raise ValueError(f"{path}: {kind} " + ", ".join(failures))

    def require(condition, message):
        if not condition:
            raise ValueError(f"{path}: {message}")

    if "type" in s:
        require(
            type(x)
            in {
                "number": (int, float),
                "integer": (int,),
                "string": (str,),
                "object": (dict,),
                "array": (list,),
                "boolean": (bool,),
            }[s["type"]],
            s["type"],
        )
    if "enum" in s:
        require(x in s["enum"], "invalid choice")
    if "const" in s:
        require(x == s["const"], "expected v2")
    if isinstance(x, dict):
        require(len(x) >= s.get("minProperties", 0), "empty")
        for k in s.get("required", []):
            require(k in x, "missing " + k)
        if "properties" in s:
            for k, v in x.items():
                require(k in s["properties"], "unknown " + k)
                validate(v, s["properties"][k], path + "." + k)
    if isinstance(x, list) and "items" in s:
        require(s.get("minItems", 0) <= len(x) <= s.get("maxItems", len(x)), "array length")
        for i, v in enumerate(x):
            validate(v, s["items"], f"{path}[{i}]")
    if isinstance(x, str):
        require(len(x) >= s.get("minLength", 0) and re.search(s.get("pattern", ""), x), "string format")
    if type(x) in (float, int):
        require(s.get("minimum", x) <= x <= s.get("maximum", x), "number range")
