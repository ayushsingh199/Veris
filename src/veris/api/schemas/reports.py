"""Report resource schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ReportResponse(BaseModel):
    """Metadata describing a run's generated HTML report.

    The rendered HTML itself is served separately, from the `download_url`
    (`GET /api/v1/reports/{run_id}/download`) — this response stays small
    and JSON-friendly regardless of report size.
    """

    model_config = ConfigDict(frozen=True)

    run_id: str = Field(..., description="The run this report was generated for.")
    generated_at: datetime = Field(..., description="When the report was generated.")
    included_sections: list[str] = Field(..., description="Names of every section populated.")
    chart_count: int = Field(..., description="Number of charts rendered in the report.")
    download_url: str = Field(..., description="Where to fetch the rendered HTML document.")
