FROM python:3.12-slim AS build
USER 1001
HEALTHCHECK CMD ["python", "-V"]

FROM python:3.12-slim AS runtime
HEALTHCHECK NONE
CMD ["python", "-V"]
