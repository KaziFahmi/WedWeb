FROM python:3.14.10-slim-bookworm

WORKDIR /wedweb

COPY requirements.txt requirements.txt
RUN pip3 install -r requirements.txt

COPY . .

WORKDIR /wedweb/src

RUN flask db init
RUN flask db migrate
RUN flask db upgrade
RUN flask seed-admin

CMD ["python3", "run.py"]