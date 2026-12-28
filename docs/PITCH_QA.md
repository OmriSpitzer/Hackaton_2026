# Adva pitch Q&A

Short answers for questions that come up while showing Adva. Numbers below are from the current combined Nahariya–Ashkelon replay at fade 0.15.

## Why did you choose Nahariya? Was it particularly well documented?

Yes. Nahariya, 8–9 January 2020, was the MVP case because the public record is unusually usable for a city flood.

It has a clear first drop: extreme rain over the Western Galilee. It then has a real ripple through one city: the narrowed Ga'aton overflows, downtown streets close, the city splits north from south, rail stops, a kindergarten floods, Ussishkin is cut off, hospital access fails, a rescuer drowns, and a senior home loses power and is evacuated the next day.

The sources are also mixed, which matters. News reports name streets, schools, and services. The State Comptroller later audited local-authority flood preparedness and found that Nahariya had no drainage master plan, no comprehensive flood procedure, and an unprepared operating center. That gives both a timeline and an official after-action check.

It is well documented for a news-and-audit case, and still incomplete as a street inventory. Papers named some roads and campuses. They did not list every OSM segment. That is why the compare page can recover the labeled impacts and still show many predicted nodes that the case file never recorded.

## Why add Ashkelon and Barzilai?

Barzilai, 9 November 2015, is the second city-scale check. The same collectors build a different city, and the held-out case is a hospital flood: streets flood, staff cannot reach the campus, and the ER and operating rooms take water. Nahariya tests a river cutting through a town. Barzilai tests a cloudburst hitting a hospital. If the graph only worked for Nahariya, that would show up here.

## Did the historical case teach the model what to predict?

No. The case is the scorecard. Replay seeds only the first drop, spreads the ripple on the standing graph, and then compares the alerts with what the case file says happened or stayed calm. Historical cases do not create arrows or set chance, lag, or severity.

## What do hit, miss, calm, and “predicted, not recorded” mean?

- **Hit:** predicted, and listed in the case as happened.
- **Miss:** listed as happened, and not predicted.
- **Calm held:** listed as did not happen, and left silent.
- **False alarm:** listed as did not happen, and predicted anyway.
- **Predicted, not recorded:** predicted, and absent from both lists. These stay unscored, because the historical record is incomplete.

On the current demo, Nahariya recovers 17 of 17 documented impacts and holds both Galilee Medical Center calm nodes. Barzilai recovers 3 of 3 and holds the mass-casualty calm node. Both replays raise 0 calm false alarms.

## Why are there hundreds of extra alerts?

Most extras are unlabeled roads, other OSM pieces of named streets, nearby schools, river sections, and gauges. Urban flood currently spreads by planar distance from a city point, so many downtown segments cross the fade together. Ranking is by expected lives, then expected money, so a short notify list is the operational product. The long extra list is a breadth problem, and the missing data for it are terrain, street drainage, and a fuller municipal impact list.

## Why rank by lives, then money?

Officials need a short list. Expected lives is ripple chance times potential lives times the last-edge life severity. Expected money is the same shape in shekels. A school or hospital with many people at risk should outrank a low-occupancy road even if both flooded.

## Is this a live warning system?

The demo is a historical replay and a city graph. A confirmed drop can also be spread live through the API. Live IMS rain, Water Authority flow, police closures, rail suspensions, and IEC outages are catalogued and not yet the seed of the demo. Version 1.0 of the wider Adva repo is the official notification loop. This ripple engine is the prediction layer that can feed that loop.

## Can this run on another Israeli city?

The collectors are city-generic: CBS locality, Ministry of Education sites, OSM roads and rivers, Water Authority streams, rail, power, and senior homes. A new city needs an area context, a standing inventory, and a local overlay for the event vocabulary. Nahariya and Ashkelon are the two cities currently built.

## What would most improve the prediction?

Official street closures and a municipal impact list. Historical IMS rain and Ga'aton or Ashkelon discharge. A digital terrain model and street drainage, so flood follows low ground. Channel geometry for the narrowed Ga'aton. A denser Nahariya power map. Named school catchments and rescue logs for cases like Ussishkin.

## What should we not claim?

Adva does not replace Home Front Command, police, or the drainage authority. It does not yet run a hydraulic flood model. It does not treat unlabeled extras as proven false alarms. The historical cases score the ripple. They do not write it.
