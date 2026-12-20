# Source this in every new shell:
export LAB_HOME="${LAB_HOME:-$HOME/aiops-lab}"
export MLFLOW_TRACKING_URI="${MLFLOW_TRACKING_URI:-http://localhost:5000}"
export MPLBACKEND="${MPLBACKEND:-Agg}"
export PYTHONPATH="${LAB_HOME}/src${PYTHONPATH:+:$PYTHONPATH}"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-2}"
export OPENBLAS_NUM_THREADS="${OPENBLAS_NUM_THREADS:-2}"
export MKL_NUM_THREADS="${MKL_NUM_THREADS:-2}"

VENV_ACTIVATE="${LAB_HOME}/.venv/bin/activate"
if [ -f "$VENV_ACTIVATE" ]; then
  # shellcheck disable=SC1090
  set +u 2>/dev/null || true
  source "$VENV_ACTIVATE"
else
  echo "[WARN] Virtualenv not found at: $VENV_ACTIVATE" >&2
fi

if [ -d "$LAB_HOME" ]; then
  cd "$LAB_HOME" || return 1
else
  echo "[WARN] LAB_HOME does not exist: $LAB_HOME" >&2
fi
