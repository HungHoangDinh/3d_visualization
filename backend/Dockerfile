FROM python:3.12

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    libgl1 \
    libglu1-mesa \
    libegl1 \
    libgles2 \
    libosmesa6 \
    libx11-6 \
    libxcb1 \
    libxext6 \
    libxrender1 \
    libsm6 \
    libgomp1 \
    xvfb \
    xauth \
    x11-xserver-utils \
    xfonts-base \
    xfonts-100dpi \
    xfonts-75dpi \
    && rm -rf /var/lib/apt/lists/*

# install uv
ADD https://astral.sh/uv/install.sh /uv-installer.sh
RUN sh /uv-installer.sh && rm /uv-installer.sh
ENV PATH="/root/.local/bin/:$PATH"

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen
COPY . .

EXPOSE 8111

CMD ["xvfb-run", "-s", "-screen 0 1024x768x24", "uv", "run", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8111", "--reload"]