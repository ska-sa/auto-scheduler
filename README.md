# Auto Scheduler

1. [Project Overview](#1-project-overview)
2. [Installation and Setup](#2-installation-and-setup)
    - [Using Docker Compose](#using-docker-compose)
    - [Running everything individually](#running-everything-individually)
3. [System Design](#3-system-design)
    - [3.1 System Architecture](#31-system-architecture)
    - [3.2 Use Case Diagram](#32-use-case-diagram)
    - [3.3 Frontend Design](#33-frontend-design)
    - [3.4 Backend Design](#34-backend-design)
4. [Scheduling Constraints](#4-scheduling-constraints)
    - [4.1 Objective Function and Scoring](#41-objective-function-and-scoring)
5. [Scheduling Algorithms](#5-scheduling-algorithms)
    - [5.1 Scheduling Problem Overview](#51-scheduling-problem-overview)
    - [5.2 Heuristic Algorithm](#52-heuristic-algorithm)
    - [5.3 Genetic Algorithm](#53-genetic-algorithm)
6. [Tech Stack](#6-tech-stack)
7. [Repository Structure](#7-repository-structure)

# 1. Project Overview

- The current manual method of scheduling radio astronomy observations at the South African Radio Astronomy Observatory (SARAO) is erroneous, time-consuming, and labor-intensive. 

- This has resulted in the underutilization of their telescopes, hence negatively impacting revenue. 

- The goal of this project is to maximize the utilization of the SARAO telescopes by proposing an Auto Scheduler to schedule radio astronomy observations for the user-defined start and end dates of the timetable without compromising any constraints. Provided algorithms are Genetic Algorithm and Simple Heuristic.

# 2. Installation and Setup

First, clone the repo:
```
git clone https://github.com/ska-sa/auto-scheduler
```

Then you need set up your environment variables. Create a copy of `.env.example` and rename it to `.env`, and then fill in all of the variables:

```
cp .env.example .env
```

There are two ways to run the app locally:
- Run everything with **Docker Compose**
- Run everything individually

## Using Docker Compose

There are two docker compose files, one is used for development and one is used for production.

### Development

The development compose file uses docker volumes to ensure changes you make reflect live on the website without rebuilding the images. The development compose file is `dev.docker-compose.yaml`.

**To run the development compose:**
```
docker compose -f dev.docker-compose.yaml up
```

### Production

The production compose file is `prod.docker-compose.yaml`. This compose does not use volumes, so the images must be rebuilt for any code changes to apply.

**To run the production compose:**
```
docker-compose -f prod.docker-compose.yaml up --build
```

## Running everything individually

### Starting the mongodb:

The MongoDB instance is started with docker:

```sh
docker compose -f dev.docker-compose.yaml up mongodb -d
```

### Running the Backend:

In a **new terminal**:

- Navigate to the `cd backend`.
- Create Virtual Environment `python -m venv .venv`.
- Activate Virtual Environment `source .venv/bin/activate`

> On **Windows**, the command to activate a virtual environment is `.venv\Scripts\Activate`

- Install python dependencies `pip install -r requirements.txt`
- Start the development server with `fastapi dev`

```sh
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
fastapi dev
```

### Running the Frontend:

> Ensure you have `nodejs`, and `angular 22` on your machine using this [guide](https://angular.dev/installation).

- Open new terminal, and `cd frontend`.
- Install dependecies `npm install`.
- Run the frontend angular app `ng serve`.

```sh
cd frontend
npm install
ng serve
```

# 3. System Design

## 3.1 System Architecture

## 3.2 Use Case Diagram

<div align="center">
    <img src="res/use-case.png" alt="Use Case" />
</div>

## 3.3 Frontend Design

<div align="center">
    <img src="res/decomposition.png" alt="Decomposition" />
</div>

## 3.4 Backend Design

### 3.4.1 Backend Architecture

### 3.4.2 Database Design (ERD)

All data lives in the `timetables` collection of the `autoscheduler` MongoDB database. Proposals and unavailable times are embedded in each timetable document rather than stored in their own collections.

```mermaid
erDiagram
    TIMETABLE ||--o{ PROPOSAL : "embeds (proposals)"
    TIMETABLE ||--o{ UNAVAILABLE_TIME : "embeds (unavailable_times)"

    TIMETABLE {
        ObjectId _id PK "MongoDB document id"
        int id UK "Sequential id used by the API"
        string name
        string start_date
        string end_date
        string is_public "Yes | No"
        string scheduling_method "genetic_algorithm | reinforcement_learning"
        string status "pending | completed | failed"
        string info "Failure or status message"
        string created_by "Creator display name"
        string csv_filename
        string date_created
        string date_modified
    }

    PROPOSAL {
        string id
        string proposal_id
        string description
        string owner_email
        string instrument_product
        string instrument_integration_time
        string instrument_band
        string instrument_pool_resources
        string instrument_center_freq
        string lst_start
        string lst_start_end
        string simulated_duration
        string night_obs
        string avoid_sunrise_sunset
        string minimum_antennas
        string general_comments
        string[] preferred_dates_start_date
        string[] preferred_dates_end_date
        string scheduled_start_datetime
        int build_time
    }

    UNAVAILABLE_TIME {
        string start_datetime
        string end_datetime
        string label
    }
```

### 3.4.3 API Endpoints

Timetable endpoints are protected by Keycloak client roles. The visibility endpoint only requires a logged-in user, but only the timetable's creator can change it.

| Method | Endpoint | Description | Access |
| --- | --- | --- | --- |
| GET | `/auth/login` | Redirect to Keycloak to log in | Public |
| GET | `/auth/callback` | Keycloak redirect target; creates the session | Public |
| GET | `/auth/me` | Get the logged-in user | Logged in |
| GET | `/auth/logout` | Clear the session and log out of Keycloak | Public |
| GET | `/api/v1/timetables/` | List public timetables and the user's own | `timetable-read` |
| GET | `/api/v1/timetables/{timetable_id}` | Get one timetable | `timetable-read` |
| GET | `/api/v1/timetables/{timetable_id}/lst_windows_utilization` | LST window utilisation (query: `lst_window_duration`, `group_by`) | `timetable-read` |
| POST | `/api/v1/timetables/` | Generate a timetable (returns 202, runs in background) | `timetable-create` |
| PATCH | `/api/v1/timetables/{timetable_id}` | Add observations to a timetable | `timetable-update` |
| PATCH | `/api/v1/timetables/rename/{timetable_id}` | Rename a timetable | `timetable-update` |
| PATCH | `/api/v1/timetables/rerun/{timetable_id}` | Regenerate a timetable | `timetable-update` |
| PATCH | `/api/v1/timetables/visibility/{timetable_id}` | Make a timetable public or private | Creator only |
| DELETE | `/api/v1/timetables/{timetable_id}` | Delete a timetable | `timetable-delete` |
| GET | `/api/v1/health` | Health check | Public |

### 3.4.4 Authentication and Authorisation

# 4. Scheduling Constraints

- Observation's priority

- Observation's lst start, and lst start end

- Whether an observation must be done at night

- Whether an observation must avoid sunrise and sunset

- Plane arrival and departure timeslots

- Maintenance time of the telescopes

- Observation's build time

- Observation's phase-up time*

- Observation's required number of antennas*

- Observation's required resouces*

# 5. Scheduling Algorithms

## 5.1 Scheduling Problem Overview

<div align="center">
    <img src="res/working-principles.png" alt="" />
</div>

## 5.2 Heuristic Algorithm

### 5.2.1 Algorithm Description

- Heuristics uses predefined usable time ranges to build a timetable sequentially.

**Heuristic Process:**

- Define usable and unusable time ranges such as maintenance windows.

- Iterate from the timetable start time to end time.

- At each usable time slot, check for valid observation proposals.

- If multiple valid proposals exists, randomly pick one from the list.

- Schedule the selected proposal and jump to the end of its block.

- Continue checking the next available times until the timetable end.

**Difference from GA:**

- Heuristics schedules observations sequentially using usable time ranges.

- GA randomly selects proposals or timetable blocks, then randomly selects usable times during evolution.

**Advantages of Heuristics:**

- Faster timetable generation.

- Lower computational cost.

- Easier to control scheduling behaviour.

**Disadvantages of Heuristics:**

- Can miss better timetable combinations.

- More dependent on predefined rules and time ranges.

- Less flexible than GA for global optimization.

### 5.2.2 Algorithm Flowchart

## 5.3 Genetic Algorithm

### 5.3.1 Algorithm Description

- Genetic Algorithm is a search and optimization technique inspired by natural selection.

**Genetic Operations:**

- Encoding a timetable solution as an Individual.

- Generating a Population of timetable Individuals.

- Evolving the Population over N Generations, which includes:

  - Computing fitness using constraints such as `clash time`, `schedule ratio`, and resource usage.

  - Selecting the fittest Individuals as Parents.

  - Crossover or Mating, which combines timetable blocks from Parents.

  - Mutation, which randomly changes timetable blocks or usable times.

- Decoding the fittest Individual after N Generations to produce the best timetable.

**Advantages of GA:**

- Explores a large solution space and avoids local optima.

- Flexible for different scheduling constraints and objectives.

- Works well for complex optimization problems.

**Disadvantages of GA:**

- Computationally expensive for large timetables.

- Requires parameter tuning such as mutation rate and population size.

- No guarantee of finding the global optimum.

### 5.3.2 Algorithm Flowchart

<div align="center">
    <img src="res/ga-flow-chart.png" alt="Genetic Algorithim Flow Chart" />
</div>

# 6. Tech Stack

# 7. Repository Structure

- **backend/**: For the backend files including the FASTAPI for Timetables, GA, SH module etc.

- **frontend/**: For the frontend angular application for generating Timetables.

- **res**: Contains images used in the README.md.

- **.gitignore**: Specifies files to ignore in version control.

- **dev.docker-compose.yaml**: Defines development Docker container configuration.

- **prod.docker-compose.yaml**: Defines production Docker container configuration.

- **README.md**: This project description file.
