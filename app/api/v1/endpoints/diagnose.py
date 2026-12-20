from fastapi import APIRouter, Depends, Query

from app.api.deps import get_runtime
from app.bootstrap import Runtime
from app.schemas.diagnosis import DiagnoseRequest, DiagnosisReport, PassageOut

router = APIRouter()


@router.post("/diagnose", response_model=DiagnosisReport)
def diagnose(request: DiagnoseRequest, runtime: Runtime = Depends(get_runtime)) -> DiagnosisReport:
    """Image GASF -> classification -> RAG -> diagnostic -> vérification -> escalade."""
    return runtime.diagnosis_service.diagnose(request)


@router.get("/knowledge/search", response_model=list[PassageOut])
def search_knowledge(
    q: str = Query(..., min_length=2),
    k: int = Query(3, ge=1, le=10),
    runtime: Runtime = Depends(get_runtime),
) -> list[PassageOut]:
    """Recherche dans la base de connaissances (utile pour inspecter le RAG)."""
    return [PassageOut(**p.as_dict()) for p in runtime.kb.search(q, k=k)]
