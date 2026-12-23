# CLEA (IROS 2025): offline check of the released agent loop. No language model and no robot is used.
#
#   docker build -t osrr/sp4595__clea-closed-loop-embodied-agent:demo .
#   docker run --rm --network none osrr/sp4595__clea-closed-loop-embodied-agent:demo
#
# The planner and critic answers are the action list shown in the authors' project video; the robots
# are a small kitchen state machine written for this check. It does not measure the paper's method.
# With an API key and the two robots, follow the README instead.
FROM python:3.10-slim-bookworm

# requirements.txt pins Pillow and PyYAML twice, which pip refuses: the newer pin of each is kept.
# Unpinned dependencies are resolved as of the release (March 2025).
WORKDIR /opt/clea
COPY requirements.txt /opt/clea/
RUN pip install --no-cache-dir uv==0.6.3 \
 && grep -v -e '^Pillow==9.5.0' -e '^PyYAML==6.0.1' requirements.txt > /opt/requirements.fixed.txt \
 && uv pip install --system --no-cache --exclude-newer 2025-03-10 -r /opt/requirements.fixed.txt

COPY . /opt/clea
RUN useradd --create-home clea
USER clea
ENV MPLBACKEND=Agg PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
CMD ["python", "docker/demo.py"]
