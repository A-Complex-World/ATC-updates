FROM python:3.13-alpine AS artifacts
WORKDIR /snapshot
COPY artifacts.json fetch_artifacts.py ./
COPY public/ ./public/
RUN python fetch_artifacts.py
FROM nginx:stable-alpine
COPY nginx.conf /etc/nginx/nginx.conf
COPY --from=artifacts /snapshot/public/ /usr/share/nginx/html/
USER nginx
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 CMD wget -q -O /dev/null http://127.0.0.1:8080/healthz || exit 1
ENTRYPOINT ["nginx"]
CMD ["-g", "daemon off;"]
