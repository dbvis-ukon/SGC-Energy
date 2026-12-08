FROM python:3.12.7-bookworm

# Faster/cleaner Python logs + no .pyc
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Set workdir to /usr/src, the code is mapped in app, but we might have other things we want like cache
WORKDIR /usr/src

# Runtime libs required by SCIP
RUN apt-get update && apt-get install -y \
    libgmp-dev \
    libtbb12 \
    zlib1g \
    libreadline8 \
    && rm -rf /var/lib/apt/lists/*

# --- build SCIP from source ---
 RUN apt-get update && apt-get install -y wget curl build-essential cmake libtbb-dev && rm -rf /var/lib/apt/lists/*
 RUN wget https://scipopt.org/download/release/scip-9.2.3.tgz \
     && tar xzf scip-9.2.3.tgz \
     && cd scip-9.2.3 && mkdir build && cd build \
     && cmake -DAUTOBUILD=ON -DCMAKE_INSTALL_PREFIX=/usr/local .. \
     && make -j$(nproc) && make install \
     && cd /usr/src && rm -rf scip-9.2.3 scip-9.2.3.tgz

# Install Python deps separately so this layer is cached
COPY requirements.txt /tmp/requirements.txt
RUN pip install --upgrade pip && pip install -r /tmp/requirements.txt

# Install curl for client requests to other containers (this is very fast)
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

# make /app importable without PYTHONPATH hacks
ENV PYTHONPATH=/app

# set up the entrypoint script
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

# run it!  (/usr/local/bin is part of the default $PATH on (most) Linux, so we can call it without explicit paths)
ENTRYPOINT ["entrypoint.sh"]

