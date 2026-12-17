"""
Perf extension models for BIDS perfusion MRI datasets.

This module implements Perf-specific classes.
"""

#  Copyright (c) 2026 by Lukas Behammer, Tobias Noak
#  University of Augsburg
#  Department of Computer Science
#  Chair of Informatics for Medical Technology
#
#  SPDX-License-Identifier: BSD-3-Clause

import os
import pathlib
from collections.abc import MutableSequence
from typing import (
    TYPE_CHECKING,
    Any,
)

from bidslab.common.specs_misc import (
    Entity,
    Run,
)
from bidslab.utils.helpers import (
    get_next_entity_ids,
    set_attr_from_dict,
    write_entities,
)

if TYPE_CHECKING:
    from bidslab.common import Datatype

PERF_SCHEMAS = {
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


# TODO data part

# ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~+


class PerfRun(Run):
    """
    Represent a ASL perfusion run.

    Parameters
    ----------
    base_path : os.PathLike | str
        Directory containing run-level ASL perfusion files.
    run_id : int
        Numeric run identifier used to resolve ``run-<index>`` entities.
    direction : PerfPhaseEncodingDirection
        Top level direction object.
    virtual_entity : bool
        Parameter to distinguish virtual and real entities.
    **kwargs : Any
        Optional acquisition link and inherited description metadata.

    See Also
    --------
    :py:class:`PerfPhaseEncodingDirection`
        Parent direction object.
    """

    def __init__(
        self,
        base_path: os.PathLike | str,
        run_id: int,
        direction: "PerfPhaseEncodingDirection",
        virtual_entity: bool = False,
        **kwargs: Any,
    ):
        super().__init__(
            base_path=base_path, run_id=run_id, virtual_entity=virtual_entity
        )

        self.root = pathlib.Path(base_path)

        self.direction: PerfPhaseEncodingDirection | None = direction

        set_attr_from_dict(self, kwargs)

    def get_top_level_entities(self) -> list[str | Any]:
        """
        Method to get all top level entities.

        Returns
        -------
        list
            A list containing the entity_ids of all top level entities.
        """
        assert self.direction is not None
        entities = self.direction.get_top_level_entities()
        entities.append(self.run_id)
        return entities

    def write(self, output_path: os.PathLike | str) -> None:
        """
        Write run-level ASL perfusion files.

        Parameters
        ----------
        output_path : os.PathLike | str
            The path where the output files will be written.
        """
        # TODO write function


class PerfPhaseEncodingDirection(Entity):
    """
    Represent a ASL perfusion phase encoding direction.

    Parameters
    ----------
    base_path : os.PathLike | str
        Directory containing direction-level ASL perfusion files.
    direction_id : str
        Direction identifier used to resolve ``dir-<label>`` entities.
    reconstruction : PerfReconstruction
        Top level direction object.
    virtual_entity : bool
        Parameter to distinguish virtual and real entities.
    **kwargs : Any
        Optional acquisition link and inherited description metadata.

    See Also
    --------
    :py:class:`PerfReconstruction`
        Parent reconstruction object.
    """

    def __init__(
        self,
        base_path: os.PathLike | str,
        direction_id: str,
        reconstruction: "PerfReconstruction",
        virtual_entity: bool = False,
        **kwargs: Any,
    ):
        super().__init__(
            _entity_name="dir",
            _entity_id=direction_id,
            _virtual_entity=virtual_entity,
        )

        self.direction_id = direction_id
        if not direction_id.startswith("dir-"):
            self.direction_id = f"dir-{direction_id}"

        self._runs: dict[str, PerfRun] | None = None

        self.root = pathlib.Path(base_path)

        self.reconstruction: PerfReconstruction | None = reconstruction

        set_attr_from_dict(self, kwargs)

    @property
    def runs(self) -> dict[str, PerfRun]:
        # numpydoc ignore=RT01
        """Return runs discovered for the ASL perfusion direction."""
        if not self._runs:
            self._runs = {}

            run_entities = get_next_entity_ids(
                self.root, "run", self.get_top_level_entities()
            )
            for key, value in run_entities.items():
                self._runs[key] = PerfRun(
                    base_path=self.root,
                    run_id=int(key.removeprefix("run-")),
                    direction=self,
                    virtual_entity=value,
                )

        return self._runs

    @runs.setter
    def runs(
        self,
        value: MutableSequence[PerfRun] | dict[str, PerfRun],
    ) -> None:
        # numpydoc ignore=GL08
        if isinstance(value, MutableSequence):
            if all(isinstance(entry, PerfRun) for entry in value):
                self._runs = {}
                for entry in value:
                    assert isinstance(entry, PerfRun)
                    assert isinstance(entry.run_id, str)
                    self._runs.update({entry.run_id: entry})
            else:
                raise TypeError("Field `Run` must be a list of PerfRun objects")
        elif isinstance(value, dict):
            self._runs = value
        else:
            raise TypeError("Field `Run` must be a list of PerfRun objects")

    def get_top_level_entities(self) -> list[str | Any]:
        """
        Method to get all top level entities.

        Returns
        -------
        list
            A list containing the entity_ids of all top level entities.
        """
        assert self.reconstruction is not None
        entities = self.reconstruction.get_top_level_entities()
        entities.append(self.direction_id)
        return entities

    def write(self, output_path: os.PathLike | str) -> None:
        """
        Write Direction-level ASL perfusion files.

        Parameters
        ----------
        output_path : os.PathLike | str
            The path where the output files will be written.
        """
        write_entities(output_path, self.runs.values())


class PerfReconstruction(Entity):
    """
    Represent a ASL perfusion reconstruction.

    Parameters
    ----------
    base_path : os.PathLike | str
        Directory containing reconstruction-level ASL perfusion files.
    reconstruction_id : str
        Reconstruction identifier used to resolve ``rec-<label>`` entities.
    acquisition : PerfAcquisition
        Top level acquisition object.
    virtual_entity : bool
        Parameter to distinguish virtual and real entities.
    **kwargs : Any
        Optional acquisition link and inherited description metadata.

    See Also
    --------
    :py:class:`PerfAcquisition`
        Parent contrast_enhancing_agent object.
    """

    def __init__(
        self,
        base_path: os.PathLike | str,
        reconstruction_id: str,
        acquisition: "PerfAcquisition",
        virtual_entity: bool = False,
        **kwargs: Any,
    ):
        super().__init__(
            _entity_name="rec",
            _entity_id=reconstruction_id,
            _virtual_entity=virtual_entity,
        )

        self.reconstruction_id = reconstruction_id
        if not reconstruction_id.startswith("rec-"):
            self.reconstruction_id = f"rec-{reconstruction_id}"

        self._directions: dict[str, PerfPhaseEncodingDirection] | None = None

        self.root = pathlib.Path(base_path)

        self.acquisition: PerfAcquisition | None = acquisition

        set_attr_from_dict(self, kwargs)

    @property
    def directions(self) -> dict[str, PerfPhaseEncodingDirection]:
        # numpydoc ignore=RT01
        """Return directions discovered for the ASL perfusion reconstruction."""
        if not self._directions:
            self._directions = {}

            dir_entities = get_next_entity_ids(
                self.root, "dir", self.get_top_level_entities()
            )
            for key, value in dir_entities.items():
                self._directions[key] = PerfPhaseEncodingDirection(
                    base_path=self.root,
                    direction_id=key,
                    reconstruction=self,
                    virtual_entity=value,
                )

        return self._directions

    @directions.setter
    def directions(
        self,
        value: (
            MutableSequence[PerfPhaseEncodingDirection]
            | dict[str, PerfPhaseEncodingDirection]
        ),
    ) -> None:
        # numpydoc ignore=GL08
        if isinstance(value, MutableSequence):
            if all(isinstance(entry, PerfPhaseEncodingDirection) for entry in value):
                self._directions = {}
                for entry in value:
                    assert isinstance(entry, PerfPhaseEncodingDirection)
                    assert isinstance(entry.direction_id, str)
                    self._directions.update({entry.direction_id: entry})
            else:
                raise TypeError(
                    "Field `Direction` must be a "
                    "list of PerfPhaseEncodingDirection objects"
                )
        elif isinstance(value, dict):
            self._directions = value
        else:
            raise TypeError(
                "Field `Direction` must be a list of PerfPhaseEncodingDirection objects"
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
        entities.append(self.reconstruction_id)
        return entities

    def write(self, output_path: os.PathLike | str) -> None:
        """
        Write Reconstruction-level ASL perfusion files.

        Parameters
        ----------
        output_path : os.PathLike | str
            The path where the output files will be written.
        """
        write_entities(output_path, self.directions.values())


class PerfAcquisition(Entity):
    """
    Represent a ASL perfusion acquisition.

    Parameters
    ----------
    base_path : os.PathLike | str
        Directory containing acquisition-level ASL perfusion files.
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

        self._reconstructions: dict[str, PerfReconstruction] | None = None

        self.root = pathlib.Path(base_path)

        self.datatype: Datatype | None = None

        set_attr_from_dict(self, kwargs)

    @property
    def reconstructions(self) -> dict[str, PerfReconstruction]:
        # numpydoc ignore=RT01
        """Return reconstrunćtions discovered for the ASL perfusion acquisition."""
        if not self._reconstructions:
            self._reconstructions = {}

            rec_entities = get_next_entity_ids(
                self.root, "rec", self.get_top_level_entities()
            )
            for key, value in rec_entities.items():
                self._reconstructions[key] = PerfReconstruction(
                    base_path=self.root,
                    reconstruction_id=key,
                    acquisition=self,
                    virtual_entity=value,
                )

        return self._reconstructions

    @reconstructions.setter
    def reconstructions(
        self,
        value: MutableSequence[PerfReconstruction] | dict[str, PerfReconstruction],
    ) -> None:
        # numpydoc ignore=GL08
        if isinstance(value, MutableSequence):
            if all(isinstance(entry, PerfReconstruction) for entry in value):
                self._reconstructions = {}
                for entry in value:
                    assert isinstance(entry, PerfReconstruction)
                    assert isinstance(entry.reconstruction_id, str)
                    self._reconstructions.update({entry.reconstruction_id: entry})
            else:
                raise TypeError(
                    "Field `Reconstruction` must be a "
                    "list of PerfReconstruction objects"
                )
        elif isinstance(value, dict):
            self._reconstructions = value
        else:
            raise TypeError(
                "Field `Reconstruction` must be a list of PerfReconstruction objects"
            )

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
        Write Acquisition-level ASL perfusion files.

        Parameters
        ----------
        output_path : os.PathLike | str
            The path where the output files will be written.
        """
        if self.reconstructions is not None:
            write_entities(output_path, self.reconstructions.values())
