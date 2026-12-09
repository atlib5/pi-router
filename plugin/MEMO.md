# MEMO

**To:** VP of Engineering, Copperline  
**From:** Ikram Alkadir  
**Subject:** Recommendation on the Pi Model Router

## Recommendation
We recommend a controlled pilot of the `pi-router` plugin. It provides a transparent, auditable, and cache-aware method for routing tasks inside Pi. However, based on our architectural findings, routing alone is not a silver bullet; it requires strict policy bounds to prevent cost spikes.

## What routing saved and cost
*(Pending final evaluation)*. Our architectural model shows that stepping down to a cheaper model (e.g., Groq) on a cold cache saves significantly. However, switching on a warm cache incurs a cache-write premium that can make the next call more expensive. The plugin prices this risk before every switch. Final savings and pass-rate deltas will be reported in `RESULTS.md`.

## What an engineer will see
Engineers will see a `/route` command that explains the last few decisions in plain language (e.g., "stayed on model X because the cache was warm and switching would cost 5x more"). At the end of a task, they get a receipt showing the model mix, total cost, cache hit rate, and the estimated cost of staying pinned to Configuration A.

## How to turn it off
Engineers can run `/route off`. This immediately disables the router, pins Pi to a single model, and ensures no further switches occur.
