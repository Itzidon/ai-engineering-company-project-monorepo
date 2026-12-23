FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    openssh-server \
    sudo \
    ufw \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -s /bin/bash brasaland

RUN mkdir -p /run/sshd

RUN install -d -o root -g brasaland -m 750 /opt/brasaland/app && \
    install -d -o brasaland -g brasaland -m 750 /var/log/brasaland && \
    install -d -o root -g root -m 700 /etc/brasaland

RUN echo "PermitRootLogin no" > /etc/ssh/sshd_config.d/00-brasaland.conf

CMD ["sleep", "infinity"]
