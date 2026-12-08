# User README

How to use the demonstrator. The interface is available in German and English; the button in the top right switches
the language.

## Layout

The app opens with a row of tabs: **Home**, **Scenario Map**, **Retrofit Calculator**, **Imprint** and **Privacy
Policy**. Click a tab to switch to it.

The **Home** page describes the project, links to both tools and lists the open data everything is based on.

## Scenario Map

Shows how different energy supply concepts would play out in the quarter.

- **Pick a scenario** in the sidebar:
    - *Optimal*: the optimized mix of heat pumps, district heating and retrofits
    - *Heat pump* or *District heating*: only one technology
    - *Custom*: your own settings, see below

  *Show base state* switches to the quarter as it is today: its energy demand, loads and retrofit potential.
- **Read the result**: the sidebar shows the annual costs, split into energy costs, network expansion and household
  costs, as well as where power and heat are fed into the networks.
- **Explore the map**: hover over buildings, clusters, network nodes and edges for details. A building's tooltip can
  open it directly in the Retrofit Calculator.
- **Map options** change the coloring (retrofit state, heating technology or both), show or hide the power and heat
  networks, and switch between a 3D and a flat view.
- **Custom scenario**: set the technology mix and retrofit level for the whole quarter or for single clusters, choose
  where the heat network may be fed, then calculate.
- **Settings** hold the cost and technical parameters of the networks, heating technologies and retrofits. *Save &
  Calculate* applies them.

## Retrofit Calculator

Estimates how retrofit measures change the heat demand and costs of a single building.

1. **Choose a building**: pick an existing address, or start from your own configuration.
2. **Check the building data** in the sidebar on the left: building type, age class, dimensions and building envelope.
   The sidebar can be collapsed to make room for the results.
3. **Select measures**: which ones were already done, and which ones should be done in the future.
4. **Adjust the costs** if needed (construction cost index, regional factor, energy prices, heat pump COP).
5. **Calculate**.

The result compares the current state with the target state: heat demand, investment costs and payback time, the single
measures ordered by cost efficiency, the heat losses per building element, and a cost estimate for heating with a heat
pump or district heating after the retrofit.

## Accuracy

All results are model-based estimates built on open data and simplified assumptions. They can differ considerably from
the real values of a single building and do not replace an energy consultation or professional planning.
