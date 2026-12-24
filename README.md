This is a wedding invitation website that I built for personal use

## Installation

### Steps if you have docker available

Clone the repository
```bash
git clone https://github.com/KaziFahmi/WedWeb.git
```
Go into the project directory
```bash
cd WedWeb
```
Build the docker image
```bash
docker build --tag wedweb .
```
Deploy the container
```bash
docker run -d -p 5000:5000 wedweb
```

### Steps if you have python3 and pip3 available
Clone the repository
```bash
git clone https://github.com/KaziFahmi/WedWeb.git
```
Go into the project directory
```bash
cd WedWeb
```
Install dependencies
```bash
pip3 install -r requirements.txt
```
Go into the source folder
```bash
cd src
```
Initialize the database
```bash
flask db init
flask db migrate
flask db upgrade
```
Seed the admin account
```bash
flask seed-admin
```
Run the application
```bash
python3 run.py
```
