# The hosted demos of doc-chat, codebase-guide and llm-mcp (with its playground page) in one image: the three
# services share the Python base and the tools, which keeps a 1 GB VM's disk and memory use down. Build from projects/:
#   docker build -f ../deploy/demo/Dockerfile -t llm-tools-demo:deploy .        (deploy.sh does this)
FROM python:3.12-slim
LABEL org.opencontainers.image.source="https://github.com/humorouswarrior/llamacpp-setup" \
      org.opencontainers.image.description="Public demos of doc-chat, codebase-guide and the llm-mcp playground" \
      org.opencontainers.image.licenses="MIT"

# git: codebase tools and commit messages · poppler-utils: PDF text and page images · tesseract: scanned PDFs
RUN apt-get -o Acquire::Retries=5 update \
 && apt-get -o Acquire::Retries=5 upgrade -y --no-install-recommends \
 && apt-get -o Acquire::Retries=5 install -y --no-install-recommends git poppler-utils tesseract-ocr tesseract-ocr-eng ca-certificates \
 && rm -rf /var/lib/apt/lists/* \
 && git config --system safe.directory '*'

# the repositories codebase-guide's demo shows: my own public projects, as published on GitHub
ARG DEMO_REPOS="query-builder commit-writer doc-chat"
RUN mkdir -p /srv/repos && for r in $DEMO_REPOS; do \
      git clone -q --depth 50 "https://github.com/humorouswarrior/$r.git" "/srv/repos/$r"; done

COPY codebase-guide/codeguide codebase-guide/codeguide-ui  /opt/llm-tools/codebase-guide/
COPY codebase-guide/ui                                    /opt/llm-tools/codebase-guide/ui
COPY doc-chat/docchat doc-chat/docchat-ui                 /opt/llm-tools/doc-chat/
COPY doc-chat/ui                                          /opt/llm-tools/doc-chat/ui
COPY doc-chat/samples                                     /opt/llm-tools/doc-chat/samples
COPY query-builder/qbuild                                 /opt/llm-tools/query-builder/qbuild
COPY commit-writer/git-ai-commit                          /opt/llm-tools/commit-writer/git-ai-commit
COPY mcp-server/llm-mcp                                   /opt/llm-tools/mcp-server/llm-mcp
COPY mcp-server/playground                                /opt/llm-tools/mcp-server/playground

# a dedicated non-root user; /data becomes each service's volume (created here so volumes start with this owner)
RUN useradd --uid 10001 --home-dir /data --no-create-home demo \
 && mkdir -p /data && chown 10001:10001 /data \
 && python3 /opt/llm-tools/mcp-server/llm-mcp --list-tools > /dev/null
ENV HOME=/data PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER 10001:10001
WORKDIR /data
