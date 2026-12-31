This is a wedding invitation website that I built for personal use

## Installation

Clone the repository
```bash
git clone https://github.com/KaziFahmi/WedWeb.git
```
Go into the project directory
```bash
cd WedWeb
```
Create the .env file by copying the .env.example file
```bash
cp .env.example .env
```
Then, edit the .env file to configure the website. This step is VERY important because all the details of the invitation page come from the .env file. Only once the .env file is prepared should one install it.

### Steps if you have docker compose available
Edit the compose.yaml file to change the volume binding to your preferred directory.

Build the docker image and deploy the container
```bash
docker compose up -d --build
```

### Steps if you have python3 and pip3 available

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
