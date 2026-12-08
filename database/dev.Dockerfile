# Use the official PostgreSQL image
FROM postgres:18-trixie

# First-start hook: the entrypoint runs everything in initdb.d exactly once
# the numeric prefixes pin that order (schema before data)

# Copy schema and restore seed script to postgres initialization directory
COPY schema.sql /docker-entrypoint-initdb.d/01_schema.sql
COPY restore_seed.sh /docker-entrypoint-initdb.d/02_restore_seed.sh
RUN chmod 755 /docker-entrypoint-initdb.d/*.sh

# Seed writer, executed by create_seed_dump() via COPY ... TO PROGRAM
COPY make_seed.sh /usr/local/bin/make_seed.sh
RUN chmod 755 /usr/local/bin/make_seed.sh

# The DB container's own mount-data holds only seed dumps and must be writable by the postgres user (uid 999).
ENV SEED_DIR=/mount-data
RUN mkdir -p /mount-data && chown postgres:postgres /mount-data

