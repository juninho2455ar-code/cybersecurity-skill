FROM python:3.12-slim AS preparation
USER 1001

FROM python:3.12-slim AS release
ARG RUN_AS
USER ${RUN_AS}
HEALTHCHECK --interval=30s CMD ["python", "-V"]
CMD ["python", "-V"]
