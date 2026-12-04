from pydantic import BaseModel, Field


class AIExtractionResult(BaseModel):
    """Validated structured output extracted from citizen complaint inputs."""

    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=3, max_length=4000)
    category_slug: str = Field(default="other-civic")
    location_text: str | None = None
    landmark: str | None = None
    ward_hint: str | None = None
    urgency_indicators: list[str] = Field(default_factory=list)
    priority_hint: str = Field(default="medium")
    detected_language: str = Field(default="en")
    confidence: float = Field(default=0.75, ge=0.0, le=1.0)
    visual_observations: str | None = None
    visual_uncertainty_note: str | None = None
    transcript: str | None = None
    ai_provider: str = Field(default="nexus-ai")
    warnings: list[str] = Field(default_factory=list)
