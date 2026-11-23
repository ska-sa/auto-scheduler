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

All data lives in the `timetables` collection of the `autoscheduler` MongoDB database. Observations and unavailable times are embedded in each timetable document rather than stored in their own collections.

> **Note:** the code and database currently call observations "proposals" (e.g. the `proposals` array). A real proposal is made up of many observations; `proposal_id` is the ID of the proposal an observation belongs to.

```mermaid
erDiagram
    TIMETABLE ||--o{ OBSERVATION : "embeds (proposals array)"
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

    OBSERVATION {
        string id
        string proposal_id "Parent proposal ID"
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

The heuristic is a deterministic, greedy scheduler. It walks through the scheduling period in 5-minute slots and, at each slot, schedules the highest-ranked observation that is allowed to start there. It is selected with the `reinforcement_learning` scheduling method and is implemented in [`backend/app/heuristics`](backend/app/heuristics).

**Heuristic Process:**

1. **Convert observations to observation blocks.** Each observation's LST start window, duration, night/sunrise constraints, preferred dates, priority (taken from its proposal ID) and instrument configuration are parsed. Observations with an invalid or zero duration are skipped.

2. **Rank the blocks.** Blocks are sorted once, so the most constrained and most important ones get first pick:
   1. Cadence observations first (start window of 1 hour or less, 7 or fewer preferred days)
   2. Priority (lower priority number first)
   3. Night-only observations
   4. Observations that avoid sunrise/sunset
   5. Observations with preferred dates
   6. Longer observations

3. **Precompute valid start slots.** For every block and every slot, the scheduler records whether the block may start there. A slot is valid when:
   - the block's LST window (converted to UTC for that day) covers it
   - the day is within the block's preferred dates
   - night-only blocks fall entirely in darkness
   - blocks avoiding sunrise/sunset don't span either
   - the observation doesn't overlap an unavailable time. Observations that already have a scheduled start time are treated as unavailable time, including their build time.

4. **Walk the schedule.** Starting at the first slot, the blocks are checked in ranked order and the **first** one that satisfies all of the following is scheduled:
   - not yet scheduled
   - valid start at the current slot
   - finishes before the end of the period
   - enough build time. If its instrument configuration differs from the previous observation, a 30-minute subarray build must fit before it without overlapping unavailable time. If the configuration is the same, only a minimum gap between observations is needed.
   - won't block a deadline. If a block with preferred dates reaches its last possible start within the next 24 hours, lower-ranked blocks that would run past that point are not chosen.

   If a block is scheduled, time jumps to the end of that block. Otherwise time advances to the next slot where something could start, skipping unavailable periods. After an unavailable period, the subarray must always be rebuilt.

5. **Finish and export.** The loop ends when every block is scheduled or the period runs out. Each observation is given its scheduled start time, or left blank if it could not be placed, and a build time if a subarray build was needed before it.

**Difference from GA:**

- Heuristics makes a single deterministic pass, committing to the best-ranked valid observation at each point in time.

- GA randomly selects observations or timetable blocks, then randomly selects usable times during evolution.

**Advantages of Heuristics:**

- Faster timetable generation.

- Lower computational cost.

- Easier to control scheduling behaviour.

**Disadvantages of Heuristics:**

- Can miss better timetable combinations.

- More dependent on predefined rules and time ranges.

- Less flexible than GA for global optimization.

### 5.2.2 Algorithm Flowchart

```mermaid
flowchart TD
    A[Convert observations<br/>to observation blocks] --> B[Rank blocks]
    B --> C[Precompute valid<br/>start slots]
    C --> D{Any block in rank order<br/>fit at current slot?}
    D -- Yes --> E[Schedule first one<br/>and add build time if needed]
    E --> F[Jump to end of block]
    D -- No --> G[Advance to next<br/>usable slot]
    F --> H{All scheduled or<br/>period over?}
    G --> H
    H -- No --> D
    H -- Yes --> I[Export start times]
```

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
