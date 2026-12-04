"""PlantUML use-case diagram for a ``UCModel`` (port of ``UseCasePlantUMLConverter``)."""
from __future__ import annotations

from textx import get_model

from ...plantuml.common import Links, header, quote_text, sanitize
from ...plantuml.presentation import PumlRenderer

_REQUIREMENT_STATUS_COLORS = {
    "APPROVED": "#D4EFDF",
    "REVIEW": "#FCF3CF",
    "DRAFT": "#D6EAF8",
    "REJECTED": "#FADBD8",
}


class UseCasesPumlRenderer(PumlRenderer):
    @staticmethod
    def _actor_id(actor) -> str:
        return "actor_" + sanitize(actor.name)

    @staticmethod
    def _use_case_id(use_case) -> str:
        return "uc_" + sanitize(use_case.name)

    @staticmethod
    def _requirement_id(requirement) -> str:
        req_model = get_model(requirement)
        return f"req_{sanitize(req_model.name)}_{sanitize(requirement.name)}"

    def render(self, model, links: Links | None = None, layout: str = "dot", omit_refines: bool = False) -> str:
        links = links or Links()
        out = header(layout)
        # Rows close together, columns far apart: a wide diagram with flat links.
        out += ["skinparam nodesep 10", "skinparam ranksep 90", ""]

        actors = list(model.actor)
        # Use cases the model contains, plus any an actor acts on or another use case includes
        # (insertion-ordered, de-duplicated).
        use_cases = dict.fromkeys(model.contains)
        for actor in actors:
            use_cases.update(dict.fromkeys(actor.acts))
        for use_case in list(use_cases):
            use_cases.update(dict.fromkeys(_includes(use_case)))
        grid = self._grid(use_cases)
        # Layout rows (column -> node id). Column 0 holds the actors, then one column per
        # include depth. Each actor sits midway between the rows of the use cases it acts on
        # (or the nearest free row below). Each requirement sits in the first empty cell right
        # of the first use case that refines it, so the refinement link is short and straight;
        # the grid keeps a refining use case's row free to its right.
        requirements = {}
        layout_rows: list[dict[int, str]] = [
            {depth + 1: self._use_case_id(u) for depth, u in row.items()} for row in grid
        ]

        row_of = {u: index for index, row in enumerate(grid) for u in row.values()}
        for actor in actors:
            rows = sorted(row_of[u] for u in actor.acts if u in row_of)
            index = (rows[0] + rows[-1]) // 2 if rows else 0
            while index < len(layout_rows) and 0 in layout_rows[index]:
                index += 1
            if index == len(layout_rows):
                layout_rows.append({})
            layout_rows[index][0] = self._actor_id(actor)
        if not omit_refines:
            for index, row in enumerate(grid):
                for depth in sorted(row):
                    requirement = getattr(row[depth], "refine", None)
                    if requirement is None:
                        continue
                    requirement_id = self._requirement_id(requirement)
                    if requirement_id in requirements:
                        continue
                    requirements[requirement_id] = requirement
                    column = depth + 2
                    while column in layout_rows[index]:
                        column += 1
                    layout_rows[index][column] = requirement_id
        # Fill every empty grid cell with an invisible spacer, so each row is a full chain of
        # neighbouring cells and the layout engine lines the rows up like a table.
        column_count = 1 + max((c for row in layout_rows for c in row), default=0)
        spacers: dict[str, str] = {}  # id -> PlantUML element kind matching its column
        for index, row in enumerate(layout_rows):
            for column in range(column_count):
                if column not in row:
                    row[column] = f"spacer_{index}_{column}"
                    spacers[row[column]] = "rectangle" if column == 0 else "usecase"

        # 1. Actors: stick figures
        for actor in actors:
            label = links.label(actor, quote_text(actor.name))
            out.append(f'actor "{label}" as {self._actor_id(actor)}')
        out.append("")

        # 2. Use cases as ellipses. No system boundary box: Graphviz routes links that leave
        #    a box around it, which would pull the requirements out of line.
        for use_case in use_cases:
            # Title in bold over the ID; the description is in the use-case table, not the diagram.
            title = getattr(use_case, "title", None)
            label = f"**{quote_text(title)}**\\n{quote_text(use_case.name)}" if title else (
                f"**{quote_text(use_case.name)}**"
            )
            label = links.label(use_case, label)

            # Red: no actor and not included; yellow: refines no requirement; blue: otherwise.
            performers = [a for a in actors if use_case in a.acts]
            included_by = [u for u in use_cases if use_case in _includes(u)]
            if not performers and not included_by:
                style = "#FADBD8"
            elif getattr(use_case, "refine", None) is None:
                style = "#FCF3CF"
            else:
                style = "#D6EAF8"
            out.append(f'usecase "{label}" as {self._use_case_id(use_case)} {style}')
        out.append("")

        # 3. Invisible spacers filling the empty grid cells (see above).
        for spacer, kind in spacers.items():
            out.append(f'{kind} " " as {spacer} #transparent;line:transparent')
        out.append("")

        # 4. Refined requirements, right of the use cases.
        if not omit_refines:
            for requirement_id, requirement in requirements.items():
                # ID only; the status still sets the box colour.
                label = links.label(requirement, quote_text(requirement.name))
                color = _REQUIREMENT_STATUS_COLORS.get(requirement.status or "", "#EAECEE")
                out.append(f'rectangle "{label}" as {requirement_id} {color}')
            out.append("")

        # 5. Associations and refinement links.
        for actor in actors:
            for use_case in actor.acts:
                out.append(f"{self._actor_id(actor)} --> {self._use_case_id(use_case)}")
        for use_case in use_cases:
            for included in _includes(use_case):
                out.append(
                    f"{self._use_case_id(use_case)} ..> "
                    f"{self._use_case_id(included)} : <<include>>"
                )
        if not omit_refines:
            for use_case in use_cases:
                requirement = getattr(use_case, "refine", None)
                if requirement is not None:
                    out.append(
                        f"{self._use_case_id(use_case)} ..> "
                        f"{self._requirement_id(requirement)} : refines"
                    )

        # 6. Layout hints (invisible), on a grid: actors, one column per include depth and
        #    the requirements; one row per layout row. With left-to-right direction, a
        #    one-dash "right" link stacks two nodes in the same column; a longer link
        #    between the cells of a row keeps them level across the columns.
        columns: dict[int, list[str]] = {}
        for row in layout_rows:
            for column, node in row.items():
                columns.setdefault(column, []).append(node)
        for column in sorted(columns):
            nodes = columns[column]
            for upper, lower in zip(nodes, nodes[1:]):
                out.append(f"{upper} -[hidden]right- {lower}")
        for row in layout_rows:
            cells = sorted(row.items())
            for (left_column, left), (right_column, right) in zip(cells, cells[1:]):
                out.append(f"{left} -[hidden]{'-' * (right_column - left_column)}> {right}")

        out.append("@enduml")
        return "\n".join(out)

    @staticmethod
    def _grid(use_cases) -> list[dict[int, object]]:
        """Lay the use cases out as a tree on a grid: column = include depth.

        Roots are walked in model order and each use case's includes in declared order.
        Leaves take rows top to bottom with an empty row between consecutive leaves; a use
        case that includes others sits midway between its first and last child. If it refines
        a requirement and that row already holds one of its descendants (which its refinement
        link would cross), it moves to the empty row just above its subtree instead. Subtrees
        span disjoint rows, so no two use cases share a cell.
        """
        included = {i for u in use_cases for i in _includes(u)}
        roots = [u for u in use_cases if u not in included] or list(use_cases)
        cells: dict[tuple[int, int], object] = {}
        placed = set()
        next_leaf = 0

        def visit(use_case, depth: int) -> int:
            nonlocal next_leaf
            placed.add(use_case)
            first_leaf = next_leaf
            child_rows = []
            for child in _includes(use_case):
                if child not in placed:  # shared or cyclic include: keep its first position
                    child_rows.append(visit(child, depth + 1))
            if child_rows:
                row = (child_rows[0] + child_rows[-1]) // 2
                blocked = any(r == row and d > depth for r, d in cells)
                if blocked and getattr(use_case, "refine", None) is not None:
                    row = first_leaf - 1  # the empty row before this subtree's first leaf
            else:
                row = next_leaf
                next_leaf += 2  # leave an empty row before the next leaf
            cells[(row, depth)] = use_case
            return row

        for use_case in [*roots, *use_cases]:  # the rest only reachable through a cycle
            if use_case not in placed:
                visit(use_case, 0)
        if not cells:
            return []
        top = min(r for r, _ in cells)  # -1 when the first subtree's root moved up
        rows: list[dict[int, object]] = [{} for _ in range(max(r for r, _ in cells) - top + 1)]
        for (row, depth), use_case in cells.items():
            rows[row - top][depth] = use_case
        return rows


def _includes(use_case) -> list:
    return list(getattr(use_case, "include", None) or [])
