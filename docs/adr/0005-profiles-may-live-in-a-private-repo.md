# Profiles may live in a private git repo, synced by every run

Cloud scheduled runs start from fresh copies of GitHub repos and can't see a profile kept only on
the operator's machine, and a profile must never enter the public joblin repo. We decided
(2026-12-18, for 0.6.0) that the profiles folder may be a clone of a private repo the operator
owns. A run pulls before it starts, commits and pushes after each phase, and stops with a report
when a push is rejected instead of merging. A Google Drive folder was rejected because every
script and step would have to copy files back and forth. Local-only profiles still work unchanged;
the cost of the repo is that the job seeker's personal data also sits in a private GitHub repo.
