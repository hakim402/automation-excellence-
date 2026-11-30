from dataclasses import dataclass

LANGUAGES = {"en": "English", "prs": "Dari", "ps": "Pashto"}


@dataclass(frozen=True)
class SiteDefinition:
    name: str
    hostname: str
    locales: tuple[str, ...]

    @property
    def default_locale(self):
        return self.locales[0]


SITES = {
    "automex": SiteDefinition("Automex", "automex.tech", ("en",)),
    "infinity": SiteDefinition("Infinity", "infinity-solutions.pro", ("prs", "ps", "en")),
}
