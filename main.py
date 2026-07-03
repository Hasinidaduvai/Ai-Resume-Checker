"""
AI Hiring Intelligence Engine — FastAPI backend.

Endpoints:
  POST /analyze-job        -> Job DNA (Phase 1)
  POST /analyze-candidate  -> Candidate Intelligence (Phase 2)
  POST /match              -> Full pipeline: ranked, explainable shortlist
  GET  /health
"""
from typing import List

from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware

from backend.models import JobIntentRequest, CandidateRequest, MatchRequest
from backend.job_intent import analyze_job
from backend.candidate_intel import analyze_candidate
from backend.matching import rank_candidates
from backend.explain import explain_shortlist
from backend.resume_parser import parse_resume_files

app = FastAPI(
    title="AI Hiring Intelligence Engine",
    description="Company Intent -> Candidate Intent -> Hiring Success",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/parse-resumes")
async def parse_resumes_endpoint(files: List[UploadFile] = File(...)):
    """Bulk resume upload: accepts multiple PDF/DOCX/TXT files and
    returns extracted text (+ a guessed candidate name) per file, so
    the client can review/edit before calling /analyze-candidate or
    /match with the resulting resume_text."""
    payload = [(f.filename, await f.read()) for f in files]
    results = parse_resume_files(payload)
    return {"results": results}


@app.post("/analyze-job")
def analyze_job_endpoint(req: JobIntentRequest):
    return analyze_job(req.job_description)


@app.post("/analyze-candidate")
def analyze_candidate_endpoint(req: CandidateRequest):
    signals = req.signals.dict() if req.signals else {}
    return analyze_candidate(req.name, req.resume_text, req.titles or [], signals)


@app.post("/match")
def match_endpoint(req: MatchRequest):
    job_intel = analyze_job(req.job_description)

    candidates_intel = []
    for c in req.candidates:
        signals = c.signals.dict() if c.signals else {}
        candidates_intel.append(analyze_candidate(c.name, c.resume_text, c.titles or [], signals))

    ranked = rank_candidates(job_intel, candidates_intel, req.job_description)
    explained = explain_shortlist(ranked)

    # Attach explanations onto the ranked results for a single response payload
    explain_by_name = {e["name"]: e for e in explained}
    shortlist = []
    for r in ranked:
        e = explain_by_name[r["name"]]
        shortlist.append({
            "rank": r["rank"],
            "name": r["name"],
            "score": r["final_score"],
            "signals": r["signals"],
            "reasons": e["reasons"],
            "risks": e["risks"],
        })

    return {
        "job_intelligence": job_intel,
        "shortlist": shortlist,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
