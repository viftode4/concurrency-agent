# Third-party benchmark programs

The MIT licence in `LICENSE` covers this project's own code: `interleavesynth/`, `frontend/`, the scripts and the evaluation harnesses. The benchmark programs below come from other people's work and keep their original authors and licences. They are included only so the results in the README can be reproduced.

- `sctbench/`: programs from SCTBench (Thomson, Donaldson and Betts, "Concurrency Testing Using Controlled Schedulers: An Empirical Study", ACM TOPC 2016), https://github.com/mc-imperial/sctbench, which itself collects programs from earlier suites, each under its own terms.
- `convul/`: concurrency-vulnerability programs from the ConVul study (Cai et al., "Detecting Concurrency Memory Corruption Vulnerabilities", ESEC/FSE 2019), modelled on real CVEs.
- `svcomp-wmm/`: weak-memory programs from the SV-COMP benchmark collection, https://gitlab.com/sosy-lab/benchmarking/sv-benchmarks, under the licences given there.
- `litmus/`: litmus tests based on standard memory-model test shapes from the literature.

If you are an author of one of these programs and want it attributed differently or removed, please open an issue.
