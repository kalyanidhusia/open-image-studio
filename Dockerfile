# GPU container for Linux servers (needs NVIDIA Container Toolkit).
#   docker build -t open-image-studio .
#   docker run --gpus all -p 7860:7860 \
#     -v $HOME/.cache/huggingface:/home/mambauser/.cache/huggingface \
#     -v $PWD/outputs:/app/outputs open-image-studio

FROM mambaorg/micromamba:latest

# Build machines usually have no GPU; force conda-forge's CUDA PyTorch build anyway.
ARG CUDA_VERSION=12.6
ENV CONDA_OVERRIDE_CUDA=${CUDA_VERSION}

COPY --chown=$MAMBA_USER:$MAMBA_USER environment.yml /tmp/environment.yml
RUN micromamba install -y -n base -f /tmp/environment.yml && \
    micromamba install -y -n base -c conda-forge "pytorch=*=cuda*" && \
    micromamba clean --all --yes

WORKDIR /app
COPY --chown=$MAMBA_USER:$MAMBA_USER . /app

EXPOSE 7860
ENV GRADIO_ANALYTICS_ENABLED=False
CMD ["python", "app.py", "--listen", "--port", "7860"]
