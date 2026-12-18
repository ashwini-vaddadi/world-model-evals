# Decide the Eval Platform's overall architecture

Type: grilling (HITL)
Status: open
Blocked by: 08, 09
Part of: [map](../map.md)

## Question

What are the **Eval Platform**'s parts (for example: sample generator, scorers, rating page, AI judge, results store, dashboard, command-line tool), and how do they connect: direct calls, a job queue, or a workflow tool? Where does each kind of state live, how does a crashed or repeated job avoid redoing or double-counting work, and what goes in the design document and diagram that ship with the repo?
