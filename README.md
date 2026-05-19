# Auto Scheduler

## Description

- The current manual method of scheduling radio astronomy observations at the South African Radio Astronomy Observatory (SARAO) is erroneous, time-consuming, and labor-intensive. 

- This has resulted in the underutilization of their telescopes, hence negatively impacting revenue. 

- The goal of this project is to maximize the utilization of the SARAO telescopes by proposing an Auto Scheduler that uses Genetic Algorithm (GA) to schedule radio astronomy observations for the user-defined start and end dates of the timetable without compromising any constraints.

## Getting Started

### Cloning the Repository

- `git clone https://github.com/ska-sa/auto-scheduler`

### Running the Backend:

- Open new terminal, and `cd backend`.

- Create Virtual Environment `virtualenv .venv`.

- Activate Virtual Environment `. .venv/bin/activate`.

- Install dependencies `pip install -r requirements.txt`.

- Install backend as executable `pip install -e .`

- Run backend script `python -m app.main`.

### Running the Frontend:

- Open new terminal, and `cd frontend`.

- Ensure you have `nodejs`, and `angular 19` on your mechine if use this [guide](https://angular.dev/installation).

- Install dependecies `npm install`.

- Run the frontend angular app `ng serve`.

### Running entire Application with Docker Compose

- Open new terminal.

- Build and start app containers `docker-compose up --build`.

## File Structure

- **backend/**: For the backend files including the FASTAPI for Timetables, GA, RL module etc.

- **frontend/**: For the frontend angular application for generating Timetables.

- **res**: Contains images used in the README.md.

- **.gitignore**: Specifies files to ignore in version control.

- **docker-compose.yaml**: Defines Docker container configuration.

- **README.md**: This project description file.

## Working Principles

The used approachs inclules genetic algorithm and heuristics

## Working Principles

The used approaches includes Genetic Algorithm (GA) and Heuristics.

### Genetic Algorithm?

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

### Heuristics?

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

## Constraints

- Observation's priority or score.

- Observation's lst start, and lst start end.

- Whether an observation must be done at night.

- Whether an observation must avoid sunrise and sunset.

- Plane arrival and departure timeslots.

- Maintenance time of the telescopes.

- Observation's build time*.

- Observation's required number of antennas*.

- Observation's required resouces*.

## Objectives

- The goal of this project is to implement an algorithm that takes user-defined start and end dates for a timetable, along with a CSV file of radio astronomy observations to be scheduled within that duration. The algorithm will generate PNG images for each week in that timeframe, effectively visualizing the scheduled observations.

## System Design

### Decomposition

<div align="center">
    <img src="res/decomposition.png" alt="Decomposition" />
</div>

### Use Case

<div align="center">
    <img src="res/use-case.png" alt="Use Case" />
</div>

### User Interfaces

#### Timetables Page

<div align="center">
    <img src="res/timetables-page-ui.png" alt="Timetables Page User Interface" />
</div>

#### Generate Timetable Page

<div align="center">
    <img src="res/generate-timetable-page-ui.png" alt="Generate Timetable Page User Interface" />
</div>

#### View Timetable Page

<div align="center">
    <img src="res/view-timetable-page-ui.png" alt="View Timetable Page User Interface" />
</div>


### Genetic Algorithm Flow Chart

<div align="center">
    <img src="res/ga-flow-chart.png" alt="Genetic Algorithim Flow Chart" />
</div>

### Working Principles

<div align="center">
    <img src="res/working-principles.png" alt="" />
</div>

### Contributing

- Contributions are welcome! Please feel free to submit a pull request or open an issue.

### License

- You can use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the software.

- Attribution is required when using or distributing the code.

- This software is provided 'as is without any express or implied warranty. Use at your own risk.