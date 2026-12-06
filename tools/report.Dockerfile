ARG WARP_IMAGE=minio/warp@sha256:72ae1b02216b51bd102b73a6923b597c092a5acc7a655c936c2f31bee897a7c5
FROM ${WARP_IMAGE} AS warp
FROM python:3.14.2-slim
ARG WARP_IMAGE
ENV REPORT_WARP_IMAGE=${WARP_IMAGE}
ENV MPLCONFIGDIR=/tmp/matplotlib PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY tools/report-requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY --from=warp /warp /usr/local/bin/warp
COPY reporting /app/reporting
COPY scripts /app/scripts
COPY tests /app/tests
ENTRYPOINT ["python", "-m", "reporting.cli"]
