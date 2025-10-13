# Genetic Algorithm Auto Scheduler

## Description

- The current manual method of scheduling radio astronomy observations at the South African Radio Astronomy Observatory (SARAO) is erroneous, time-consuming, and labor-intensive. 

- This has resulted in the underutilization of their telescopes, hence negatively impacting revenue. 

- The goal of this project is to maximize the utilization of the SARAO telescopes by proposing an Auto Scheduler that uses Genetic Algorithm (GA) to schedule radio astronomy observations for the user-defined start and end dates of the timetable without compromising any constraints.

## Getting Started

### Cloning the Repository

- `git clone https://github.com/ska-sa/genetic-algorithm-auto-scheduler`

### Running the Fake API:

- Open new terminal, and `cd fake`.

- Install `json-server` package using `npm install json-server`.

- Download the latest [obs_data.json](https://drive.google.com/file/d/1UPLtzHVAgxMaIVx9trm67oDKz342xu6x/view?usp=sharing) file [here](https://drive.google.com/file/d/1UPLtzHVAgxMaIVx9trm67oDKz342xu6x/view?usp=sharing).

- Run the the server `json-server obs_data.json`.

### Running the Backend:

- Open new terminal, and `cd backend`.

- Create Virtual Environment `virtualenv venv`.

- Activate Virtual Environment `. venv/bin/activate`.

- Install dependecies `pip install -r requirements.txt`.

- Run backend script `python main.py`.

### Running the Frontend:

- Open new terminal, and `cd frontend`.

- Ensure you have `nodejs`, and `angular 19` on your mechine if use this [guide](https://angular.dev/installation).

- Install dependecies `npm install`.

- Run the frontend angular app `ng serve`.

### Running entire Application with Docker Compose

- Open new terminal.

- Build and start app containers `docker-compose up --build`.

### File Structure

- **backend/**: For the backend files including the FASTAPI for Timetables, and GA module.

- **fake/**: For the fake KATStore and ObsData API.

- **frontend/**: For the fake frontend angular application for generating Timetables.

- **res**: Contains images used in the README.md.

- **.gitignore**: Specifies files to ignore in version control.

- **docker-compose.yaml**: Defines Docker container configuration.

- **README.md**: This project description file.

## What is Genetic Algorithm?

- Genetic Algorithm is a computer science technique that uses natural selection and genetic operations to find the best solution to a problem.

## Genetic Operations

- Encoding of a solution as an Individual.

- Generating a list of individuals to form a Population.

- Evolution of Individuals in a Population over N Generations, which includes:
    
    - Computing an Individual's fitness in terms of the constraints such as `clash time` and `schedule ratio`.

    - Selection of the fittest Individuals as Parents.

    - Crossover or Mating, which copies genetic material from Parents to Offspring.

    - Mutation, which modifies the genetic material of the generated Offspring.

- Decoding the fittest individuals after N Generations, yielding the best solution.

## Advantages of GA

- Global optimization: As it explores the entire solution space, hence avoiding local optima.

- Adaptability and versatility: It can be adapted to various optimization problems, including those with continuous, discrete, and multi-objective constraints.

- Parallelism: The population of solutions allows for easy parallel processing.

## Disadvantages of GA

- Computational Cost: It can be computationally intensive, especially for large-scale problems.

- Parameter Tuning: Finding the optimal settings for parameters like population size, mutation rate, and crossover probabilities.

- Lack of Guarantee: There's no guarantee that a genetic algorithm will converge to a global optimum.

## Constraints

- Proposal's priority or score.

- Proposal's lst start, and lst start end.

- Proposal's night observation.

- Proposal's avoid sunrise and sunset.

- Plane arrival and departure timeslots.

- Maintenance time of the telescopes.

- Proposal's build time*.

- Proposal's required number of antennas*.

- Proposal's required resouces*.

## Objectives

- The goal of this project is to implement an algorithm that takes user-defined start and end dates for a timetable, along with a CSV file of radio astronomy observation proposals to be scheduled within that duration. The algorithm will generate PNG images for each week in that timeframe, effectively visualizing the scheduled proposals.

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