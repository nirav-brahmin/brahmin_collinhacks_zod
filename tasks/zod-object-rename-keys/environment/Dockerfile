# Shared base image: zod @ v4.5.4, deps installed, built. Network used at BUILD time only.
FROM node:24.23.0-bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates python3 jq \
 && rm -rf /var/lib/apt/lists/* \
 && npm i -g pnpm@10.12.1
ARG ZOD_COMMIT=e8e206fa33ac5fe7ce20a2beb12d57b1cb3df653
WORKDIR /app
RUN git clone --filter=blob:none https://github.com/colinhacks/zod.git zod \
 && cd zod && git checkout -q ${ZOD_COMMIT} \
 && git config user.email factory@local && git config user.name factory
WORKDIR /app/zod
ENV HUSKY=0 CI=1
RUN pnpm install --frozen-lockfile && pnpm build
