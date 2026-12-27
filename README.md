# Tailsitter-transition

Flight data, parameters, CFD results and plotting scripts for the paper:

> **Development and Flight-Log Analysis of a 3D-Printed Dual-Motor Tailsitter UAV:
> Thrust Margin and Elevon Authority in the Hover-to-Cruise Transition**
>
> Mahdi Moussa, Hussein Mazeh, Hussein Kassem, Jihad Sahili
>
> Scientific Research Center in Engineering (CRSI), Faculty of Engineering,
> Lebanese University, Hadath, Beirut, Lebanon

The vehicle is a dual-motor tailsitter with a 3D-printed airframe (PLA+ and PETG),
flown with the tailsitter mode of ArduPlane 4.6.2 on a Matek H743-Wing V3 flight
controller. This repository holds everything needed to check the flight results of
the paper and to reproduce its figures.


## Contents

| Folder       | What it holds                                                       |
|--------------|---------------------------------------------------------------------|
| `logs/`      | Onboard ArduPilot DataFlash logs (.bin) of both flights             |
| `params/`    | Full parameter set of each flight, extracted from the logs          |
| `cfd/`       | Steady CFD results at 25 m/s (forces, moments and coefficients)     |
| `airframe/`  | Physical parameters of the vehicle (Table 1 of the paper)           |
| `figures/`   | Flight-test and CFD figures of the paper (PDF)                      |
| `scripts/`   | Log parser and the script that regenerates every figure             |
| `videos/`    | Flight-test videos                                                  |


## The two flights

| Item                                  | Flight 1                  | Flight 2                     |
|---------------------------------------|---------------------------|------------------------------|
| Log file                              | flight1_intended_3s.bin   | flight2_intended_5s.bin      |
| Intended transition                   | 70 deg pitch-over in 3 s  | 70 deg pitch-over in 5 s     |
| Q_TAILSIT_RAT_FW recorded in the log  | 18 deg/s                  | 18 deg/s                     |
| Measured commanded pitch-down rate    | 17.9 deg/s                | 17.9 deg/s                   |
| Forward transition completed after    | 3.86 s                    | 4.08 s                       |
| Conditions                            | calm                      | strong wind                  |
| Mode after the transition             | MANUAL                    | QLAND (back transition, land)|
| Outcome                               | ~12 m altitude loss,      | climbed through transition,  |
|                                       | crash after MANUAL        | safe landing                 |

As explained in Section 6.2 of the paper, different transition rates were intended
for the two flights, but the parameters recorded at start-up in both logs show the
same rate of 18 deg/s. The two flights therefore used the same transition settings.
The paper compares them on what actually differed: the hover throttle set by the
pilot before the transition, the wind, and the mode selected after the transition.

### Key events (log time, seconds since boot)

| Event                                              | Flight 1        | Flight 2            |
|----------------------------------------------------|-----------------|---------------------|
| Transition command (QSTABILIZE -> STABILIZE), t=0  | 107.22          | 199.43              |
| "Transition FW done"                               | 111.08          | 203.51              |
| Mode change after the transition                   | 111.28 (MANUAL) | 204.33 (QLAND)      |
| "Transition VTOL done"                             | -               | 206.43 (2 s limit)  |


## Opening the logs

The .bin files are standard ArduPilot DataFlash logs. They open in:

- Mission Planner (DataFlash Logs -> Review a Log)
- MAVExplorer or pymavlink
- the small parser included here:

```python
import sys; sys.path.insert(0, "scripts")
from dataflash import parse
log = parse("logs/flight2_intended_5s.bin")
t = log["ATT"]["TimeUS"] / 1e6      # time since boot [s]
pitch = log["ATT"]["Pitch"]         # [deg]
```

Messages used in the paper:

| Message    | Content                                |
|------------|----------------------------------------|
| ATT        | attitude (desired and measured)        |
| BARO       | altitude                               |
| RCOU       | actuator outputs                       |
| RCIN       | pilot inputs                           |
| ARSP       | airspeed                               |
| MODE, MSG  | mode changes and transition messages   |
| PARM       | parameters                             |

Notes for reading the data:

- **Pitch convention.** While VTOL control is active, ArduPilot logs the tailsitter
  pitch relative to hover (0 deg = hover). Between the end of the forward transition
  and the end of the back transition, it logs pitch in the fixed-wing frame
  (0 deg = level). The figures convert both to pitch from the horizon (90 deg = hover).
- **Actuator outputs (RCOU), in microseconds:**

  | Channel | Output        | Range       | Trim | Note     |
  |---------|---------------|-------------|------|----------|
  | C1      | left motor    | 1100 - 1900 | -    |          |
  | C2      | right motor   | 1100 - 1900 | -    |          |
  | C3      | right elevon  | 1200 - 2000 | 1600 | reversed |
  | C4      | left elevon   | 1500 - 2300 | 1900 |          |

  The figures show the elevons as a fraction of their travel (+/-1 = limits).
- **Airspeed.** The airspeed sensor was logged but not used for control
  (ARSPD_USE = 0). Values in hover are affected by the propeller slipstream.
- **Battery.** 4S LiPo, 5000 mAh.


## Reproducing the figures

Requires Python 3 with numpy and matplotlib:

```
pip install -r requirements.txt
python scripts/make_figures.py
```

The script reads the two logs and cfd/aero_coefficients_25ms.csv, and writes all
figures into figures/, with t = 0 at the transition command.


## CFD data

cfd/aero_coefficients_25ms.csv gives the results of the steady ANSYS Fluent
simulations at 25 m/s (air density 1.225 kg/m^3) and angles of attack of 1, 3 and
5 deg. Only half of the airframe was simulated, with a symmetry plane at the
centerline.

| Columns                                       | Meaning                                  |
|-----------------------------------------------|------------------------------------------|
| lift_half_N, drag_half_N, moment_half_Nm      | half-model results                       |
| lift_full_N, drag_full_N, moment_full_Nm      | doubled, for the full aircraft           |
| CL, CD, Cm                                    | full-wing area S = 0.40 m^2 and mean     |
|                                               | aerodynamic chord c = 0.376 m            |


## Citation

If you use this data, please cite the paper (full reference to be added on
publication).


## Contact

- Mahdi Moussa: mahdi.moussa.3@st.ul.edu.lb
- Hussein Mazeh (corresponding author): hussein.mazeh.1@ul.edu.lb
