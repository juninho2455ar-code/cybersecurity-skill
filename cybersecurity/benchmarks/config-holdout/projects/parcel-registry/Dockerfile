FROM python:3.12-slim AS build
USER 0
HEALTHCHECK CMD ["python", "-V"]

FROM python:3.12-slim AS runtime
USER parcelapp
CMD ["python", "-V"]
