from __future__ import annotations


def normalize_model_aliases(value: object) -> dict[str, str]:
    if not isinstance(value, dict):
        raise ValueError("model_aliases 必须是 JSON 对象")

    aliases: dict[str, str] = {}
    for source, target in value.items():
        if not isinstance(source, str) or not isinstance(target, str):
            raise ValueError("模型别名和目标模型必须是字符串")
        source, target = source.strip(), target.strip()
        if not source or not target:
            raise ValueError("模型别名和目标模型不能为空")
        if source in aliases:
            raise ValueError("模型别名不能重复")
        aliases[source] = target

    if aliases.keys() & set(aliases.values()):
        raise ValueError("模型别名必须直接指向实际模型，不能指向其他别名或自身")
    return aliases
