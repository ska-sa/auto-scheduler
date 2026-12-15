# Auto Scheduler

- [Auto Scheduler](#auto-scheduler)
- [1. Project Overview](#1-project-overview)
- [2. Installation and Setup](#2-installation-and-setup)
  - [2.1 Using Docker Compose](#21-using-docker-compose)
    - [2.1.1 Development](#211-development)
    - [2.1.2 Production](#212-production)
  - [2.2 Running everything individually](#22-running-everything-individually)
    - [2.2.1 Starting the mongodb:](#221-starting-the-mongodb)
    - [2.2.2 Running the Backend:](#222-running-the-backend)
    - [2.2.3 Running the Frontend:](#223-running-the-frontend)
- [3. Repository Structure and Technology Stack](#3-repository-structure-and-technology-stack)
- [4. System Design](#4-system-design)
  - [4.1 System Architecture](#41-system-architecture)
  - [4.2 Use Case Diagram](#42-use-case-diagram)
  - [4.3 Frontend Design](#43-frontend-design)
  - [4.4 Backend Design](#44-backend-design)
    - [4.4.1 Database Design (ERD)](#441-database-design-erd)
    - [4.4.2 API Endpoints](#442-api-endpoints)
    - [4.4.3 Authentication and Authorisation](#443-authentication-and-authorisation)
- [6. Scheduling](#6-scheduling)
  - [6.1 Scheduling Constraints](#61-scheduling-constraints)
  - [6.2 Scheduling Problem Overview](#62-scheduling-problem-overview)
  - [6.3 Heuristic Algorithm](#63-heuristic-algorithm)
    - [6.3.1 Flowchart](#631-flowchart)
    - [6.3.2 Heuristic Process](#632-heuristic-process)
  - [6.4 Genetic Algorithm](#64-genetic-algorithm)
    - [6.4.1 Flowchart](#641-flowchart)
    - [6.4.2 Genetic Operations](#642-genetic-operations)
  - [6.5 Comparing the two algorithms](#65-comparing-the-two-algorithms)

# 1. Project Overview

- The current manual method of scheduling radio astronomy observations at the South African Radio Astronomy Observatory (SARAO) is erroneous, time-consuming, and labor-intensive. 

- This method has resulted in the underutilization of the telescope. 

- The goal of this project is to maximize the utilization of the SARAO telescopes by proposing an Auto Scheduler to schedule radio astronomy observations for the user-defined start and end dates of the timetable without compromising any constraints. Provided algorithms are Genetic Algorithm and Simple Heuristic.

# 2. Installation and Setup

First, clone the repo:
```
git clone https://github.com/ska-sa/auto-scheduler
```

Then you need to set up your environment variables. Create a copy of `.env.example` and rename it to `.env`, and then fill in all of the variables or download the a `.env` file from [here](https://drive.google.com/drive/u/0/folders/1BzuAMl6AIdRnI_4iwE48wVQd1lgSA9HY):

```
cp .env.example .env
```

There are two ways to run the app locally:
- Run everything with **Docker Compose**
- Run everything individually

## 2.1 Using Docker Compose

There are two docker compose files, one is used for development and one is used for production.

### 2.1.1 Development

The development compose file uses docker volumes to ensure changes you make reflect live on the website without rebuilding the images. The development compose file is `dev.docker-compose.yaml`.

**To run the development compose:**
```
docker compose -f dev.docker-compose.yaml up
```

### 2.1.2 Production

The production compose file is `prod.docker-compose.yaml`. This compose does not use volumes, so the images must be rebuilt for any code changes to apply.

**To run the production compose:**
```
docker compose -f prod.docker-compose.yaml up --build
```

## 2.2 Running everything individually

### 2.2.1 Starting the mongodb:

The MongoDB instance is started with docker:

```sh
docker compose -f dev.docker-compose.yaml up mongodb -d
```

### 2.2.2 Running the Backend:

In a **new terminal**:

- Navigate to the backend `cd backend`.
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

### 2.2.3 Running the Frontend:

> Ensure you have `nodejs`, and `angular 22` on your machine using this [guide](https://angular.dev/installation).

- Open new terminal, and `cd frontend`.
- Install dependencies `npm install`.
- Run the frontend angular app `ng serve`.

```sh
cd frontend
npm install
ng serve
```

# 3. Repository Structure and Technology Stack 

| Component | Technology | Description |
|---|---|---|
| **Backend** (`backend/`) | 🐍 Python · FastAPI · MongoDB | REST API, timetable management, MongoDB database, Keycloak authentication, and scheduling algorithms (Genetic Algorithm and Heuristics). |
|  **Frontend** (`frontend/`) | 🅰️ Angular · TypeScript | Web application for timetable generation, management, visualization, and interaction. |
| **Scheduling & Optimization** (`backend/app/ga`, `backend/app/heuristics`) | Genetic Algorithm · Heuristic Algorithms | Generates and optimizes telescope observation schedules using evolutionary and heuristic approaches. |
| **Reverse Proxy** (`proxy/`) | Nginx | Reverse proxy configuration for production deployment and routing. |
| **Authentication & Access Control** | Keycloak | User authentication, identity management, and role-based access control. |
| **Containerization & Deployment** | Docker · Docker Compose | Containerized application services with separate development and production configurations. |
|**SSL Configuration** (`proxy/ssl/`) | SSL/TLS | Scripts for generating self-signed SSL certificates. |
|**Documentation** (`documentation/`) | Draw.io  | Architecture, system design diagrams, and diagram-generation scripts. |
| **Version Control** | Git · `.gitignore` | Source code version control and management of excluded files. |
| **Configuration** | `.env.example` | Template for the environment variables required to configure and run the application. |
|  **Development Environment** | `dev.docker-compose.yaml` | Docker configuration for running the application in development. |
| **Production Environment** | `prod.docker-compose.yaml` | Docker configuration for production deployment. |
| **Project Documentation** | `README.md` | Project overview, setup instructions, documentation, and usage guidance. |

# 4. System Design

## 4.1 System Architecture
```mermaid
sequenceDiagram
    actor User
    participant FE as Angular Frontend
    participant N as Nginx
    participant API as FastAPI
    participant KC as Keycloak
    participant AL as GA / Heuristics
    participant DB as MongoDB

    User->>FE: Generate timetable
    FE->>N: HTTP API request
    N->>API: Forward request
    API->>KC: Verify access token / authorization
    KC-->>API: Authenticated user / permissions
    API->>AL: Generate schedule
    AL->>DB: Retrieve / save scheduling data
    DB-->>AL: Data
    AL-->>API: Generated timetable
    API->>DB: Persist timetable
    DB-->>API: Confirmation
    API-->>N: Timetable response
    N-->>FE: API response
    FE-->>User: Display timetable
```
## 4.2 Use Case Diagram

```mermaid
flowchart LR
    User((User))

    subgraph System[" "]
        Login([Log In / Log Out])
        View([View Timetables])
        Generate([Generate Timetable])
        Details([View Timetable Details])
        Rerun([Run Timetable Again])
        Rename([Rename Timetable])
        Visibility([Make Timetable<br/>Public or Private])
        Add([Add Observations])
        Delete([Delete Timetable])

        Upload([<i>Upload Observations CSV</i>])
        Unavailable([<i>Configure Unavailable Times</i>])
        Choose([<i>Choose Observations</i>])
        Schedule([<i>Schedule Observations<br/>with GA or Heuristic</i>])
        LST([<i>View LST Utilisation</i>])
        Unscheduled([<i>View / Download<br/>Unscheduled Observations</i>])
    end

    User --> Login & View & Generate & Details & Rerun & Rename & Visibility & Add & Delete
    Generate -. "«include»" .-> Upload
    Generate -. "«include»" .-> Unavailable
    Generate -. "«include»" .-> Choose
    Generate -. "«include»" .-> Schedule
    Add -. "«include»" .-> Upload
    Add -. "«include»" .-> Schedule
    Rerun -. "«include»" .-> Schedule
    Details -. "«extend»" .-> LST
    Details -. "«extend»" .-> Unscheduled
```

## 4.3 Frontend Design

```mermaid
flowchart TD
    Root[<b>Auto Scheduler</b>]

    subgraph Landing
        direction TB
        L1[<i>Log In with Keycloak</i>]
    end

    subgraph Timetables
        direction TB
        T1[<i>Display a List of Timetables<br/>and their Utilisation Stats</i>]
        T2[<i>Allow user to Run Again,<br/>Rename, and Delete Timetable</i>]
        T3[<i>Allow user to Add<br/>Observations from a CSV/ OPT</i>]
        T4[<i>Allow the creator to Make<br/>Timetable Public or Private</i>]
        T5[<i>Navigate to Timetable Details<br/>or Generate Timetables</i>]
        T1 ~~~ T2 ~~~ T3 ~~~ T4 ~~~ T5
    end

    subgraph Details[Timetable Details]
        direction TB
        D1[<i>Display Timetable<br/>in a Calendar</i>]
        D2[<i>Display Observation Attribute<br/>Values on Hover</i>]
        D3[<i>Display LST Utilisation Chart</i>]
        D4[<i>List and Download<br/>Unscheduled Observations</i>]
        D1 ~~~ D2 ~~~ D3 ~~~ D4
    end

    subgraph Generate[Generate Timetables]
        direction TB
        G1[<i>Step 1: Enter Dates and<br/>Visibility, Upload CSV</i>]
        G2[<i>Step 2: Configure<br/>Unavailable Times</i>]
        G3[<i>Step 3: Choose Observations</i>]
        G4[<i>Step 4: Choose GA<br/>or Heuristic</i>]
        G1 ~~~ G2 ~~~ G3 ~~~ G4
    end

    Root --> Landing & Timetables & Details & Generate
```

## 4.4 Backend Design

### 4.4.1 Database Design (ERD)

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
        string scheduling_method "genetic_algorithm | simple heuristics"
        string status "pending | completed | failed"
        string info "Failure or status message"
        string created_by "Creator display name"
        string source "CSV filenames or OPT query details"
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

### 4.4.2 API Endpoints

Timetable endpoints are protected by Keycloak client roles. The visibility endpoint only requires a logged-in user, but only the timetable's creator can change it.

| Method | Endpoint | Description | Access |
| --- | --- | --- | --- |
| GET | `/auth/login` | Redirect to Keycloak to log in | Public |
| GET | `/auth/callback` | Keycloak redirect target; creates the session | Public |
| GET | `/auth/me` | Get the logged-in user | Logged in |
| GET | `/auth/logout` | Clear the session and log out of Keycloak | Public |
| GET | `/api/v1/timetables/` | List public timetables and the user's own, newest first (query: `page` from 0, `page_size` default 20, 0 for all) | `timetable-read` |
| GET | `/api/v1/timetables/count` | Count the timetables the list endpoint can return | `timetable-read` |
| GET | `/api/v1/timetables/{timetable_id}` | Get one timetable | `timetable-read` |
| GET | `/api/v1/timetables/{timetable_id}/lst_windows_utilization` | LST window utilisation (query: `lst_window_duration`, `group_by`) | `timetable-read` |
| GET | `/api/v1/health` | Health check | Public |
| POST | `/api/v1/timetables/` | Generate a timetable (returns 202, runs in background) | `timetable-create` |
| PATCH | `/api/v1/timetables/{timetable_id}` | Add observations to a timetable | `timetable-update` |
| PATCH | `/api/v1/timetables/rename/{timetable_id}` | Rename a timetable | `timetable-update` |
| PATCH | `/api/v1/timetables/rerun/{timetable_id}` | Regenerate a timetable | `timetable-update` |
| PATCH | `/api/v1/timetables/visibility/{timetable_id}` | Make a timetable public or private | Creator only |
| DELETE | `/api/v1/timetables/{timetable_id}` | Delete a timetable | `timetable-delete` |

### 4.4.3 Authentication and Authorisation

Authentication and Authorization is done via Keycloak as a dedicated security layer integrated with FastAPI.

- **Authentication**: Keycloak verifies the user's identity and issues access tokens (typically JWTs).
- **Authorization**: FastAPI checks the user's roles and permissions to determine whether they are allowed to access specific endpoints or perform actions.
- **Token validation:** The backend validates incoming access tokens before processing protected requests.
- **Role-based access control (RBAC)**: Permissions can be assigned based on roles, for example, who can create, view, modify, or delete timetables.


# 6. Scheduling 

## 6.1 Scheduling Constraints

**Hard constraints** (enforced by both the heuristic and the GA):

- **LST window:** an observation must start within its LST start and LST start end times, converted to UTC for that day.

- **Night observations:** observations marked as night-only must take place entirely at night.

- **Sunrise and sunset:** observations marked to avoid sunrise and sunset must not span either.

- **Preferred dates:** observations with preferred dates may only start on those dates.

- **Unavailable times:** no observation or build may overlap a user-defined unavailable time, such as flights to and from site or telescope maintenance. Presets for these are available when generating a timetable.

- **Build time:** a 30-minute subarray build is required before an observation whose instrument configuration differs from the previous observation's, and after every unavailable period.

- **No overlaps:** only one observation can run at a time.

- **Timetable period:** observations must finish before the end of the timetable.

**Planned** (not yet implemented):

- Observation's phase-up time

## 6.2 Scheduling Problem Overview

```mermaid
classDiagram
    direction LR

    class Input["Observation"] {
        +id: str
        +description: str
        +proposal_id: str
        +owner_email: str
        +instrument_product: str
        +instrument_integration_time: str
        +instrument_band: str
        +instrument_pool_resources: str
        +instrument_center_freq: str
        +lst_start: str
        +lst_start_end: str
        +simulated_duration: str
        +night_obs: str
        +avoid_sunrise_sunset: str
        +minimum_antennas: str
        +general_comments: str
        +preferred_dates_start_date: list~str~
        +preferred_dates_end_date: list~str~
        +scheduled_start_datetime: empty
        +build_time: 0
    }

    class Unavailable["Unavailable Time"] {
        +start_datetime: str
        +end_datetime: str
        +label: str
    }

    class Scheduler["Auto Scheduler (GA or Heuristic)"]

    class Output["Observation"] {
        +id: str
        +description: str
        +proposal_id: str
        +owner_email: str
        +instrument_product: str
        +instrument_integration_time: str
        +instrument_band: str
        +instrument_pool_resources: str
        +instrument_center_freq: str
        +lst_start: str
        +lst_start_end: str
        +simulated_duration: str
        +night_obs: str
        +avoid_sunrise_sunset: str
        +minimum_antennas: str
        +general_comments: str
        +preferred_dates_start_date: list~str~
        +preferred_dates_end_date: list~str~
        +scheduled_start_datetime: str
        +build_time: int
    }

    Input "*" --> Scheduler
    Unavailable "*" --> Scheduler
    Scheduler --> "*" Output
```

## 6.3 Heuristic Algorithm


The heuristic is a deterministic, greedy scheduler. It walks through the scheduling period in 5-minute slots and, at each slot, schedules the highest-ranked observation that is allowed to start there. It is selected with the `reinforcement_learning` scheduling method and is implemented in [`backend/app/heuristics`](backend/app/heuristics).

### 6.3.1 Flowchart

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

### 6.3.2 Heuristic Process

**1. Create a list of observation blocks** 
   Each observation's LST start window, duration, night/sunrise constraints, preferred dates, priority (taken from its proposal ID) and instrument configuration are parsed. Observations with an invalid or zero duration are skipped.

**2. Rank the blocks** 
   Blocks are sorted once, so the most constrained and most important ones get first pick:
   1. "Cadence" observations (start window of 1 hour or less, and 7 or fewer preferred days). This is not technically what a cadence observation is, but observations with very short windows tend to be cadence observations, so we rank them higher to make sure that they are scheduled during those windows.
   2. Priority (A == 0, B1 == 1 and B2 == 2)
   3. Night-only observations
   4. Observations that avoid sunrise/sunset
   5. Observations with preferred dates
   6. Longer observations

**3. Precompute valid start slots** 
   For every block and every slot, the scheduler records whether the block may start there. A slot is valid when:
   - the block's LST window (converted to UTC for that day) covers it
   - the day is within the block's preferred dates
   - night-only blocks fall entirely in darkness
   - blocks avoiding sunrise/sunset don't span either
   - the observation doesn't overlap an unavailable time. Observations that already have a scheduled start time are treated as unavailable time, including their build time.

**4. Walk the schedule** 
   Starting at the first slot, the blocks are checked in ranked order and the **first** one that satisfies all of the following is scheduled:
   - not yet scheduled
   - valid start at the current slot
   - finishes before the end of the period
   - enough build time. If its instrument configuration differs from the previous observation, a 30-minute subarray build must fit before it without overlapping unavailable time. If the configuration is the same, only a minimum gap between observations is needed.
   - won't block a deadline. If a block with preferred dates reaches its last possible start within the next 24 hours, lower-ranked blocks that would run past that point are not chosen.

   If a block is scheduled, time jumps to the end of that block. Otherwise time advances to the next slot where something could start, skipping unavailable periods. After an unavailable period, the subarray must always be rebuilt.

**5. Finish and export** 
   The loop ends when every block is scheduled or the period runs out. Each observation is given its scheduled start time, or left blank if it could not be placed, and a build time if a subarray build was needed before it.



## 6.4 Genetic Algorithm

The genetic algorithm (GA) evolves a population of complete timetables and returns the best one it finds based on a fitness function as a criteria.  It is selected with the `genetic_algorithm` scheduling method and is implemented in [`backend/app/ga/main.py`](backend/app/ga/main.py).

Each individual is a full timetable. The GA always builds a timetable from scratch.  Because the GA is random, each run gives a different result, which is why only GA timetables can be run again. Existing start times are discarded when a timetable is run again or when observations are added to it.

### 6.4.1 Flowchart

```mermaid
flowchart TD
    Start([Start]) --> Population[/Generate <b>Population</b>/]
    Population --> Sort[/<b>Sort</b> Individuals by Fitness/]
    Sort --> Check{Perfect fitness or<br/>nth Generation?}
    Check -- No --> Elite[/Keep the top 25% and a<br/><b>Mutated</b> copy of the best/]
    Elite --> Select[/<b>Select</b> Parents at random<br/>from the top half/]
    Select --> Crossover[/<b>Crossover</b> of the Parents<br/>to get Offspring/]
    Crossover --> Mutation[/<b>Mutation</b> of Offspring/]
    Mutation --> NextGen[Set <b>Next Gen</b> as Elite<br/>Individuals and Offspring]
    NextGen --> Sort
    Check -- Yes --> Fittest[Get the <b>Fittest</b> Individual]
    Fittest --> Stop([End])
```

### 6.4.2 Genetic Operations

| Parameter | Value |
| --- | --- |
| Population size | 10 |
| Generations | 250 (stops early at fitness 1.0) |
| Surviving elite | Top 25% |
| Parent pool | Top 50% |
| Mutation rate | 10% for children, 30% for the copy of the best |
| Random gap | 15% chance, 1–60 minutes |
| Observations tried per step | 5 |
| Build time | 30 minutes |

**1. Initial population** 
10 individuals are each packed from the start of the period. Randomness in packing gives each one a different timetable.

**2. Evolve for up to 250 generations** 
Each generation:
   - **Sort** the individuals by fitness. Stop early if the best fitness reaches 1.0, meaning every observation is scheduled with no idle time.
   - **Elitism.** The top 25% survive unchanged, except that the second-best is replaced with a mutated copy of the best.
   - **Selection.** For each remaining slot, two parents are picked at random from the top half.
   - **Crossover.** A random pivot time is chosen. The child takes the first parent's observations that finish before the pivot and the second parent's observations that start (including build time) after it. Everything else is unscheduled.
   - **Mutation.** With a 10% chance, a random pivot time is chosen, every observation ending after it is unscheduled, and the timeline is packed again from the pivot.
  
**3. Return the fittest individual.** Its start times and build times are saved to the timetable.


**Packing a timetable:**

Individuals are built by packing observations chronologically, which guarantees that no two observations clash. Packing walks from a start time to the end of the period:

1. Skip over any unavailable time.
2. With a 15% chance, insert a random gap of 1–60 minutes. This keeps the population diverse.
3. Otherwise, try up to 5 random unscheduled observations and schedule the first one that:
   - finishes before the end of the period, without crossing midnight
   - starts inside its LST window
   - meets its night-only and avoid sunrise/sunset constraints
   - falls within one of its preferred date ranges, if it has any
   - doesn't overlap unavailable time, including its build time.

   A 30-minute subarray build is added before the observation if its instrument configuration (product, centre frequency, integration time, band and pool resources) differs from the previous observation, or if it follows an unavailable period.
4. If nothing fits, advance by 1 minute and try again.

**Fitness:**

```
fitness = time utilisation × schedule ratio

time utilisation = (observation time + build time) / total time in the period
schedule ratio   = scheduled observations / total observations
```

Both terms range from 0 to 1, so the GA favours timetables that schedule more observations and leave fewer gaps. Observation priority is not part of the fitness.

## 6.5 Comparing the two algorithms

**Difference between Heuristics and GA:**

- Heuristics makes a single deterministic pass, committing to the best-ranked valid observation at each point in time.

- GA builds many random timetables and evolves them with crossover and mutation, keeping the one with the best fitness.

**Advantages of Heuristics:**

- Faster timetable generation.

- Lower computational cost.

- Easier to control scheduling behaviour.

**Advantages of GA:**

- Optimises the timetable as a whole for utilisation and number of observations scheduled.

- Explores a large solution space and can escape local optima.

- Packing guarantees timetables without clashes.

**Disadvantages of Heuristics:**

- Can miss better timetable combinations.

- More dependent on predefined rules and time ranges.

- Less flexible than GA for global optimization.


**Disadvantages of GA:**

- Computationally expensive, so best suited to short periods with fewer observations (up to about a week or 500 observations).

- Non-deterministic: each run gives a different timetable.

- Ignores observation priority.

- Requires parameter tuning such as mutation rate and population size.

- No guarantee of finding the global optimum.
  
