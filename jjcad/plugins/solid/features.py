"""Box and Fillet features."""

from __future__ import annotations

from jjcad.api import Feature, RegenContext, coded, shapes


class BoxFeature(Feature):
    """Axis-aligned box at the origin.

    params: ``length`` (X), ``width`` (Y), ``height`` (Z); each a number in mm
    or the name of a document parameter.
    """

    type_name = "Box"

    def execute(self, ctx: RegenContext) -> None:
        result = shapes.make_box(
            ctx.resolve(self.params["length"]),
            ctx.resolve(self.params["width"]),
            ctx.resolve(self.params["height"]),
        )
        ctx.new_body(self, result)


class FilletFeature(Feature):
    """Constant-radius fillet on edges of an existing body.

    params: ``body`` (body id), ``edges`` (list of stable edge ids), ``radius``.
    """

    type_name = "Fillet"

    def execute(self, ctx: RegenContext) -> None:
        body = ctx.body(self.params["body"])
        edge_ids = list(self.params["edges"])
        missing = [e for e in edge_ids if e not in body.names]
        if missing:
            raise coded(KeyError(f"Edge(s) no longer exist on {body.id}: {', '.join(missing)}"), "feature.element.missing", ids=missing)
        edges = [body.names.shape_of(e) for e in edge_ids]
        result = shapes.fillet(body.shape, edges, ctx.resolve(self.params["radius"]))
        ctx.replace_body(body.id, self, result, consumed=edge_ids)
