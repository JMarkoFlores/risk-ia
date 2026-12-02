"""Scientific Experimentation and Research API router (Section 6)."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database import get_db
from app.models.experiment import Experiment, ExperimentResult
from app.models.user import User
from app.schemas.experiment import (
    ExperimentCreate, ExperimentResponse, ExperimentDetailResponse
)
from app.dependencies import get_current_user
from app.services.experiment_service import (
    run_synthetic_benchmark_experiment,
    export_experiment_csv
)

router = APIRouter(prefix="/experiments", tags=["Investigación Científica"])


@router.get("", response_model=List[ExperimentResponse])
def list_experiments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List registered scientific experiments and evaluation benchmarks."""
    experiments = db.query(Experiment).order_by(desc(Experiment.created_at)).all()
    return [ExperimentResponse.model_validate(e) for e in experiments]


@router.post("/benchmark", response_model=ExperimentResponse)
def execute_benchmark_experiment(
    exp_in: ExperimentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Execute reproducible scientific experiment on synthetic cybersecurity benchmark dataset.
    Calculates Cohen's Quadratic Weighted Kappa, MAE for Probability and Impact, and Concordance Rate.
    Data is explicitly labeled as synthetic for scientific integrity.
    """
    experiment = run_synthetic_benchmark_experiment(
        db,
        code=exp_in.code,
        title=exp_in.title,
        objective=exp_in.objective,
        sample_size=exp_in.sample_count,
        model_name=exp_in.model_used
    )
    return ExperimentResponse.model_validate(experiment)


@router.get("/{experiment_id}", response_model=ExperimentDetailResponse)
def get_experiment_details(
    experiment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve full experiment results with individual cases and statistical metrics."""
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if not experiment:
        raise HTTPException(status_code=404, detail="Experimento no encontrado.")
    return ExperimentDetailResponse.model_validate(experiment)


@router.get("/{experiment_id}/export-csv")
def download_experiment_csv(
    experiment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Export experiment results to CSV for statistical analysis in R, SPSS or Python."""
    experiment = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if not experiment:
        raise HTTPException(status_code=404, detail="Experimento no encontrado.")

    csv_data = export_experiment_csv(experiment)
    filename = f"Experimento_{experiment.code}_Resultados.csv"
    
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
