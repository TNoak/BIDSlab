"""
Fmap extension models for BIDS fieldmap MRI datasets.

This module implements Fmap-specific classes.
"""

#  Copyright (c) 2026 by Lukas Behammer, Tobias Noak
#  University of Augsburg
#  Department of Computer Science
#  Chair of Informatics for Medical Technology
#
#  SPDX-License-Identifier: BSD-3-Clause

import os
import pathlib

from collections.abc import MutableMapping, MutableSequence, Sequence
from dataclasses import asdict
from typing import (
    TYPE_CHECKING,
    Any,
)
from warnings import warn

import pandas as pd

from bidslab.common.base import BaseTask
from bidslab.common.specs_misc import (
    Entity,
    Event,
    Institution,
    Run,
    get_events_from_files,
    write_events_to_files,
)
from bidslab.extensions.mri.mri_common import (
    MRICommonMetadata,
    MRIHardware,
)
from bidslab.settings import get_settings_value
from bidslab.utils.dict_manipulation import clean_dict
from bidslab.utils.exceptions import (
    FieldEntryNotValidError,
    FieldMissingWarning,
)
from bidslab.utils.helpers import (
    append_path,
    get_files,
    get_json_files,
    get_next_entity_ids,
    parse_json_sidecar,
    set_attr_from_dict,
    write_entities,
    write_nii,
    write_json,
    get_higher_directories,
    load_nii_data,
)
from bidslab.utils.string_manipulation import to_snakecase

if TYPE_CHECKING:
    from bidslab.common import Datatype


B0_DATATYPES = {
    "magnitude1",
    "magnitude2",
    "phasediff",
    "phase1",
    "phase2",
    "fieldmap",
    "magnitude",
}

B0_PEPOLAR_DATATYPES = {"epi"}

B1_PLUS_DATATYPES = {
    "TB1DAM",
    "TB1map",
    "TB1EPI",
    "TB1AFI",
    "TB1RFM",
    "TB1TFL",
    "TB1SRGE",
}

B1_MINUS_DATATYPES = {"RB1map", "RB1COR"}

B1_DATATYPES = {
    "TB1DAM",
    "TB1map",
    "TB1EPI",
    "TB1AFI",
    "TB1RFM",
    "TB1TFL",
    "TB1SRGE",
    "RB1map",
    "RB1COR",
}

FMAP_SCHEMAS = {
    "hardware": {
        "manufacturer",
        "manufacturers_model_name",
        "device_serial_number",
        "station_name",
        "software_versions",
        "hardcopy_device_software_version",
        "magnetic_field_strength",
        "recieve_coil_name",
        "recieve_coil_active_elements",
        "number_recieve_coil_active_elements",
        "gradient_set_type",
        "mr_transmit_coil_sequence",
        "matrix_coil_mode",
        "coil_combination_method",
        "number_transmit_coil_active_elements",
        "table_position",
    },
    "institution": {
        "institution_name",
        "institution_address",
        "institutional_department_name",
    },
}

# b0 simple acq - run - chunk (magnitude1, magnitude2,phasediff,phase1,phase2,fieldmap,magnitude)
# b0 pepolar acq - ce - rec - dir - run - part - chunk (epi)


# b1+ acq - ce - rec - run - flip - inv - part - chunk (TB1DAM)
# b1+ acq - ce - rec - run - echo - flip - inv - part - chunk (TB1EPI, TB1AFI, TB1RFM, TB1TFL, TB1SRGE)
# b1+ acq - ce - rec - run - chunk (TB1map)

# b1- acq - ce - rec - run - chunk (RB1map)
# b1- acq - ce - rec - run - echo - flip - inv - part - chunk (RB1COR)


# TODO data handling


class FmapData(MRICommonMetadata):
    pass


class FmapChunk(Entity):
    pass


class FmapPart(Entity):
    pass


class FmapInversionTime(Entity):
    pass


class FmapFlipAngle(Entity):
    pass


class FmapEcho(Entity):
    pass


class FmapRun(Run):
    pass


class FmapPhaseEncodingDirection(Entity):
    pass


class FmapReconstruction(Entity):
    """
    Represent a Fmap reconstruction.

    Parameters
    ----------
    base_path : os.PathLike | str
        Directory containing reconstruction-level Fmap files.
    reconstruction_id : str
        Reconstruction identifier used to resolve ``rec-<label>`` entities.
    contrast_enhancing_agent : FmapContrastEnhancingAgent
        Top level contrast_enhancing_agent object.
    fmap_type : str
        Type of Fieldmap (B0_pepolar, B1_minus, B1_plus).
    virtual_entity : bool
        Parameter to distinguish virtual and real entities.
    **kwargs : Any
        Optional acquisition link and inherited description metadata.

    See Also
    --------
    :py:class:`FmapContrastEnhancingAgent`
        Parent contrast_enhancing_agent object.
    """

    def __init__(
        self,
        base_path: os.PathLike | str,
        reconstruction_id: str,
        contrast_enhancing_agent: "FmapContrastEnhancingAgent",
        fmap_type: str,
        virtual_entity: bool = False,
        **kwargs: Any,
    ):
        super().__init__(
            _entity_name="rec",
            _entity_id=reconstruction_id,
            _virtual_entity=virtual_entity,
        )

        self.fmap_type: str = fmap_type

        self.reconstruction_id = reconstruction_id
        if not reconstruction_id.startswith("rec-"):
            self.reconstruction_id = f"rec-{reconstruction_id}"

        self._b1_runs: dict[str, FmapRun] | None = None
        self._b0_pepolar_directions: dict[str, FmapPhaseEncodingDirection] | None = None

        self.root = pathlib.Path(base_path)

        self.contrast_enhancing_agent: FmapContrastEnhancingAgent | None = (
            contrast_enhancing_agent
        )

        set_attr_from_dict(self, kwargs)

    @property
    def b1_runs(self) -> dict[str, FmapRun] | None:
        # numpydoc ignore=RT01
        """Return runs discovered for the B1 Fmap reconstruction."""
        if not self._b1_runs:
            self._b1_runs = {}

            run_entities = get_next_entity_ids(
                self.root,
                "run",
                self.get_top_level_entities(),
                file_ending=B1_DATATYPES,
            )
            for key, value in run_entities.items():
                self._b1_runs[key] = FmapRun(
                    base_path=self.root,
                    run_id=int(key.removeprefix("run-")),
                    fmap_type=self.fmap_type,
                    reconstruction=self,
                    virtual_entity=value,
                )

        return self._b1_runs

    @b1_runs.setter
    def b1_runs(
        self,
        value: MutableSequence[FmapRun] | dict[str, FmapRun],
    ) -> None:
        # numpydoc ignore=GL08
        if isinstance(value, MutableSequence):
            if all(isinstance(entry, FmapRun) for entry in value):
                self._b1_runs = {}
                for entry in value:
                    assert isinstance(entry, FmapRun)
                    assert isinstance(entry.run_id, str)
                    self._b1_runs.update({entry.run_id: entry})
            else:
                raise TypeError("Field `Run` must be a list of FmapRun objects")
        elif isinstance(value, dict):
            self._b1_runs = value
        else:
            raise TypeError("Field `Run` must be a list of FmapRun objects")

    @property
    def b0_pepolar_directions(self) -> dict[str, FmapPhaseEncodingDirection] | None:
        # numpydoc ignore=RT01
        """Return directions discovered for the B0 pepolar Fmap reconstruction."""
        return self._b0_pepolar_directions

    @b0_pepolar_directions.setter
    def b0_pepolar_directions(
        self,
        value: (
            MutableSequence[FmapPhaseEncodingDirection]
            | dict[str, FmapPhaseEncodingDirection]
        ),
    ) -> None:
        # numpydoc ignore=GL08
        pass

    def get_top_level_entities(self) -> list[str | Any]:
        """
        Method to get all top level entities.

        Returns
        -------
        list
            A list containing the entity_ids of all top level entities.
        """
        assert self.contrast_enhancing_agent is not None
        entities = self.contrast_enhancing_agent.get_top_level_entities()
        entities.append(self.reconstruction_id)
        return entities

    def write(self, output_path: os.PathLike | str) -> None:
        """
        Write Reconstruction-level Fmap files.

        Parameters
        ----------
        output_path : os.PathLike | str
            The path where the output files will be written.
        """
        if self.b1_runs:
            write_entities(output_path, self.b1_runs.values())
        if self.b0_pepolar_directions:
            write_entities(output_path, self.b0_pepolar_directions.values())


class FmapContrastEnhancingAgent(Entity):
    """
    Represent a Fmap contrast enhancing agent.

    Parameters
    ----------
    base_path : os.PathLike | str
        Directory containing ce-level Fmap files.
    contrast_enhancing_agent_id : str
        CEA identifier used to resolve ``ce-<label>`` entities.
    acquisition : FmapAcquisition
        Top level acquisition object.
    fmap_type : str
        Type of Fieldmap (B0_pepolar, B1_minus, B1_plus).
    virtual_entity : bool
        Parameter to distinguish virtual and real entities.
    **kwargs : Any
        Optional acquisition link and inherited description metadata.

    See Also
    --------
    :py:class:`FmapAcquisition`
        Parent acquisition object.
    """

    def __init__(
        self,
        base_path: os.PathLike | str,
        contrast_enhancing_agent_id: str,
        acquisition: "FmapAcquisition",
        fmap_type: str,
        virtual_entity: bool = False,
        **kwargs: Any,
    ):
        super().__init__(
            _entity_name="ce",
            _entity_id=contrast_enhancing_agent_id,
            _virtual_entity=virtual_entity,
        )

        self.fmap_type: str = fmap_type

        self.contrast_enhancing_agent_id = contrast_enhancing_agent_id
        if not contrast_enhancing_agent_id.startswith("ce-"):
            self.contrast_enhancing_agent_id = f"ce-{contrast_enhancing_agent_id}"

        self._reconstructions: dict[str, FmapReconstruction] | None = None

        self.root = pathlib.Path(base_path)

        self.acquisition: FmapAcquisition | None = acquisition

        set_attr_from_dict(self, kwargs)

    @property
    def reconstructions(self) -> dict[str, FmapReconstruction]:
        # numpydoc ignore=RT01
        """Return reconstructions discovered for the Fmap ce."""
        if not self._reconstructions:
            self._reconstructions = {}

            rec_entities = get_next_entity_ids(
                self.root, "rec", self.get_top_level_entities()
            )
            for key, value in rec_entities.items():
                self._reconstructions[key] = FmapReconstruction(
                    base_path=self.root,
                    reconstruction_id=key,
                    fmap_type=self.fmap_type,
                    contrast_enhancing_agent=self,
                    virtual_entity=value,
                )

        return self._reconstructions

    @reconstructions.setter
    def reconstructions(
        self,
        value: MutableSequence[FmapReconstruction] | dict[str, FmapReconstruction],
    ) -> None:
        # numpydoc ignore=GL08
        if isinstance(value, MutableSequence):
            if all(isinstance(entry, FmapReconstruction) for entry in value):
                self._reconstructions = {}
                for entry in value:
                    assert isinstance(entry, FmapReconstruction)
                    assert isinstance(entry.reconstruction_id, str)
                    self._reconstructions.update({entry.reconstruction_id: entry})
            else:
                raise TypeError(
                    "Field `Reconstruction` must be a "
                    "list of FmapReconstruction objects"
                )
        elif isinstance(value, dict):
            self._reconstructions = value
        else:
            raise TypeError(
                "Field `Reconstruction` must be a list of FmapReconstruction objects"
            )

    def get_top_level_entities(self) -> list[str | Any]:
        """
        Method to get all top level entities.

        Returns
        -------
        list
            A list containing the entity_ids of all top level entities.
        """
        assert self.acquisition is not None
        entities = self.acquisition.get_top_level_entities()
        entities.append(self.contrast_enhancing_agent_id)
        return entities

    def write(self, output_path: os.PathLike | str) -> None:
        """
        Write ContrastEnhancingAgent-level Fmap files.

        Parameters
        ----------
        output_path : os.PathLike | str
            The path where the output files will be written.
        """
        write_entities(output_path, self.reconstructions.values())


class FmapAcquisition(Entity):
    """
    Represent a Fmap acquisition.

    Parameters
    ----------
    base_path : os.PathLike | str
        Directory containing acquisition-level Fmap files.
    acquisition_id : str
        Acquisition identifier used to resolve ``acq-<label>`` entities.
    virtual_entity : bool
        Parameter to distinguish virtual and real entities.
    **kwargs : Any
        Optional acquisition link and inherited description metadata.
    """

    def __init__(
        self,
        base_path: os.PathLike | str,
        acquisition_id: str,
        virtual_entity: bool = False,
        **kwargs: Any,
    ):
        super().__init__(
            _entity_name="acq",
            _entity_id=acquisition_id,
            _virtual_entity=virtual_entity,
        )

        self.acquisition_id = acquisition_id
        if not acquisition_id.startswith("acq-"):
            self.acquisition_id = f"acq-{acquisition_id}"

        self._b0_fmap_runs: dict[str, FmapRun] | None = None
        self._b0_pepolar_fmap_contrast_enhancing_agents: (
            dict[str, FmapContrastEnhancingAgent] | None
        ) = None
        self._b1_fmap_contrast_enhancing_agents: (
            dict[str, FmapContrastEnhancingAgent] | None
        ) = None

        self.root = pathlib.Path(base_path)

        self.datatype: Datatype | None = None

        set_attr_from_dict(self, kwargs)

    @property
    def b0_fmap_runs(self) -> dict[str, FmapRun] | None:
        pass

    @b0_fmap_runs.setter
    def b0_fmap_runs(
        self, value: MutableSequence[FmapRun] | dict[str, FmapRun]
    ) -> None:
        pass

    @property
    def b0_pepolar_fmap_contrast_enhancing_agents(
        self,
    ) -> dict[str, FmapContrastEnhancingAgent] | None:
        pass

    @b0_pepolar_fmap_contrast_enhancing_agents.setter
    def b0_pepolar_fmap_contrast_enhancing_agents(
        self,
        value: (
            MutableSequence[FmapContrastEnhancingAgent]
            | dict[str, FmapContrastEnhancingAgent]
        ),
    ) -> None:
        pass

    @property
    def b1_fmap_contrast_enhancing_agents(
        self,
    ) -> dict[str, FmapContrastEnhancingAgent] | None:
        pass

    @b1_fmap_contrast_enhancing_agents.setter
    def b1_fmap_contrast_enhancing_agents(
        self,
        value: (
            MutableSequence[FmapContrastEnhancingAgent]
            | dict[str, FmapContrastEnhancingAgent]
        ),
    ) -> None:
        pass

    def get_top_level_entities(self) -> list[str | Any]:
        """
        Method to get all top level entities.

        Returns
        -------
        list
            A list containing the entity_ids of all top level entities.
        """
        assert self.datatype is not None
        entities = self.datatype.get_top_level_entities()
        entities.append(self.acquisition_id)
        return entities

    def write(self, output_path: os.PathLike | str) -> None:
        """
        Write Acquisition-level Fmap files.

        Parameters
        ----------
        output_path : os.PathLike | str
            The path where the output files will be written.
        """
        if self.b0_fmap_runs is not None:
            write_entities(output_path, self.b0_fmap_runs.values())
        if self.b0_pepolar_fmap_contrast_enhancing_agents is not None:
            write_entities(
                output_path, self.b0_pepolar_fmap_contrast_enhancing_agents.values()
            )
        if self.b1_fmap_contrast_enhancing_agents is not None:
            write_entities(output_path, self.b1_fmap_contrast_enhancing_agents.values())
