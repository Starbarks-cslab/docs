"""Puml render abstract class"""
from abc import ABC, abstractmethod

from .common import Links

class PumlRenderer(ABC):
    def render_views(self, model, links: Links, layout: str, omit_refines: bool) -> dict[str, str]:
        """Map output suffixes to PlantUML sources. Most models have one view."""
        return {"": self.render(model, links, layout, omit_refines=omit_refines)}

    @abstractmethod
    def render(self, model, links: Links | None = None, layout: str = "dot", omit_refines: bool = False) -> str:
        """Render the given PlantUML code to the specified output file."""
        pass
