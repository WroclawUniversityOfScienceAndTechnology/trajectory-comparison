# PHYTMO dataset attribution

Sara García-de-Villa, Ana Jiménez-Martín and Juan Jesús García-Domínguez,
*A database of physical therapy exercises with variability of execution collected by wearable sensors*,
V0.1 (2022), [Zenodo dataset, DOI 10.5281/zenodo.6319979](https://doi.org/10.5281/zenodo.6319979).

The deposited dataset is licensed under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/).
The original deposit metadata, including the `cc-by-4.0` licence identifier, are retained in `zenodo_record.json`.
This licence applies to PHYTMO, not to the separate private MedBand recordings.

Related data descriptor: García-de-Villa, S., Jiménez-Martín, A. and García-Domínguez, J.J.,
*Scientific Data* **9**, 266 (2022), [DOI 10.1038/s41597-022-01387-2](https://doi.org/10.1038/s41597-022-01387-2).

`optical_selected.zip` repackages the **356 original interpolated optical rigid-body CSV files** used in the MedBand article:
elbow flexion/extension (EFE), arm elevation (EAH) and squat (SQT). Original member paths, file contents and headers are retained without alteration.
This is a selected subset of the larger PHYTMO deposit, not the entire dataset or its original whole ZIP.
Member SHA-256 checksums in `download_manifest.csv` match the previously downloaded study inputs.
`archive_manifest.json` identifies this local repackaging; it is not the checksum of Zenodo's original full archive.

Analysis transformations are performed by the supplied code and saved separately: extraction of XYZ board positions,
complete-case exclusions, uniform arc-length resampling, the specified translations, geometric comparison and participant-level summaries.
They do not alter these original files. The original and exploratory protocols are retained as `PROTOCOL.md` and `REVIEW_AMENDMENT_PROTOCOL.md`.

Please cite both dataset and descriptor when using these inputs. The authors of PHYTMO do not endorse the MedBand reanalysis by virtue of this reuse.
