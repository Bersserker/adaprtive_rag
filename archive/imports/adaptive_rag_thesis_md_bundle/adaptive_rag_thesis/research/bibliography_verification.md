# Bibliography Verification Log

**Verification date:** 22 December 2026.

**Meaning of “verified”:** Title, authors, year, and publication venue/status were checked against an official publisher, ACL Anthology, scholarly index, or the authors' arXiv record. This does **not** mean that every paper's methods and results were audited in full text. Content-based assertions requiring detailed numerical evidence must still be checked in the full paper.

| Key | Publication/status | Verification URL | Metadata status | Further review |
|---|---|---|---|---|
| `lewis2020rag` | NeurIPS 2020 | https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html | Verified | Review definitions and experiment scope |
| `robertson2009bm25` | Foundations and Trends in IR, 2009; DOI 10.1561/1500000019 | https://doi.org/10.1561/1500000019 | Verified by bibliographic index | Confirm PDF pagination if required by institution |
| `cormack2009rrf` | ACM SIGIR 2009; DOI 10.1145/1571941.1572114 | https://doi.org/10.1145/1571941.1572114 | Verified | Verify exact RRF formula and rank constants |
| `karpukhin2020dpr` | EMNLP 2020; DOI 10.18653/v1/2020.emnlp-main.550 | https://aclanthology.org/2020.emnlp-main.550/ | Verified | Study experimental data and limitations |
| `gao2023survey` | arXiv initial preprint 2023, arXiv:2312.10997 | https://arxiv.org/abs/2312.10997 | Verified preprint metadata | Freeze and cite chosen revision consistently |
| `jeong2024adaptive` | NAACL 2024; DOI 10.18653/v1/2024.naacl-long.389 | https://aclanthology.org/2024.naacl-long.389/ | Verified | Read classifier training-label design |
| `asai2024selfrag` | ICLR 2024 | https://proceedings.iclr.cc/paper_files/paper/2024/hash/25f7be9694d7b32d5cc670927b8091e1-Abstract-Conference.html | Verified | Inspect evaluation and overhead accounting |
| `yan2026crag` | Findings IJCNLP-AACL 2026; DOI 10.18653/2026.findings-aacl.151 | https://aclanthology.org/2026.findings-aacl.151/ | Verified official publication | Earlier arXiv:2401.15884 appeared in 2024; do not cite both as separate discoveries |
| `thakur2021beir` | NeurIPS Datasets and Benchmarks 2021 | https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/65b9eea6e1cc6bb9f0cd2a47751a186f-Abstract-round2.html | Verified | Confirm evaluation unit and relevance judgments |
| `es2024ragas` | EACL 2024 System Demonstrations; DOI 10.18653/v1/2024.eacl-demo.16 | https://aclanthology.org/2024.eacl-demo.16/ | Verified | Verify API metric definitions before implementation |
| `friel2024ragbench` | arXiv 2024, arXiv:2407.11005 | https://arxiv.org/abs/2407.11005 | Verified preprint metadata | Check released dataset license, labels, and splits |
| `liu2024lost` | TACL 2024; DOI 10.1162/tacl_a_00638 | https://aclanthology.org/2024.tacl-1.9/ | Verified | Review exact long-context conditions |
| `posokhov2026hybrid` | Machine Learning and Knowledge Extraction 2026; DOI 10.3390/make8040091 | https://www.mdpi.com/2504-4990/8/4/91 | Verified | **High priority** full-text novelty overlap |
| `lee2026techdocrag` | AI 2026; DOI 10.3390/ai7050161 | https://www.mdpi.com/2673-2688/7/5/161 | Verified | **High priority** technical artifact evaluation and relation labels |
| `anand2026drag` | arXiv preprint 2026, arXiv:2609.17709 | https://arxiv.org/abs/2609.17709 | Verified preprint authors/title/date | **High priority**; page includes draft-like placeholder metadata, so do not claim peer review |

## Source integrity notes

1. **CRAG year:** The earlier CRAG preprint was circulated in 2024, but an official peer-reviewed ACL Anthology publication is dated 2026. The bibliography uses the official 2026 publication and notes the earlier preprint.
2. **Recent literature:** Omitting 2026 studies would risk an overbroad or inaccurate novelty claim. Always include and critically compare `posokhov2026hybrid`, `lee2026techdocrag`, and `anand2026drag`.
3. **Preprints:** `gao2023survey`, `friel2024ragbench`, and `anand2026drag` are identified in this bibliography by arXiv records. Do not silently assign a conference or journal venue.
4. **Paper-level claims:** Current chapter text deliberately describes research mechanisms and intended relevance rather than copying performance numbers that have not been independently checked in full text.
5. **Possible bibliographic formatting issue:** A paper's author spelling may differ between metadata pages and PDF (e.g., abbreviated given names); keep the chosen publisher record and re-check before submission.

## Final acceptance checklist

- [x] All cited keys exist in `references.bib` at the time of this draft.
- [x] The nearest 2026 prior work is represented.
- [x] Published works are distinguished from preprints.
- [ ] Read the complete methods and results of the closest related studies.
- [ ] Verify every thesis claim about a numerical finding against its source table or figure.
- [ ] Select an institutional bibliography style and export citations accordingly.
- [ ] Re-run verification before thesis submission in 2027.
