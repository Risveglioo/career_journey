class SkillNormalizer:
    def __init__(self, aliases: dict[str, list[str]]) -> None:
        self._canonical_by_key: dict[str, str] = {}
        self._aliases = aliases
        for canonical, values in aliases.items():
            for value in [canonical, *values]:
                self._canonical_by_key[self._key(value)] = canonical

    @staticmethod
    def _key(value: str) -> str:
        return " ".join(value.casefold().split())

    def normalize(self, skill_name: str) -> str:
        stripped = skill_name.strip()
        return self._canonical_by_key.get(self._key(stripped), stripped)

    def aliases_for(self, canonical_name: str) -> list[str]:
        return list(self._aliases.get(canonical_name, []))

