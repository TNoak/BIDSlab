#  Copyright (c) 2026 by Lukas Behammer, Tobias Noak
#  University of Augsburg
#  Department of Computer Science
#  Chair of Informatics for Medical Technology
#
#  SPDX-License-Identifier: BSD-3-Clause


import pathlib

import pytest
from mimesis.enums import FileType

import bidslab as abk

SYSTEMS = ["linux", "darwin", "win64"]
PATH_TYPES = ["pathlib", "str"]
FILE_TYPES = list(FileType)


#  289    186    140     10    26%
class TestSession:
    def test_attr_setting(self):
        # Setup
        args = {
            "session_id": "test",
            "acq_time": "10",
            "pathology": 1,
            "hed": "some hed",
            "datatypes": {
                "anat": abk.common.specs_datatype.Datatype("some/base_path", "anat")
            },
        }

        # Test
        ses = abk.common.specs_summary.Session("some_base/path", **args)
        assert ses.root == pathlib.Path("some_base/path")
        for attr, value in args.items():
            assert getattr(ses, attr) == value

    # TODO write tests
    def test_scans(self):
        pass

    def test_scans_no_participant(self):
        pass

    def test_scans_no_dataset(self):
        pass

    def test_scans_setter_mapping(self):
        # Setup
        ses = abk.common.specs_summary.Session("some_base/path", "test")
        scan_seq = [
            {"filename": "some_file"},
            {"filename": "some_other_file"},
        ]

        # Test
        ses.scans = scan_seq
        scans = ses.scans
        assert scans[0].filename == pathlib.Path("some_file")
        assert scans[1].filename == pathlib.Path("some_other_file")

    def test_scans_setter_objects(self):
        # Setup
        ses = abk.common.specs_summary.Session("some_base/path", "test")
        scan_seq = [
            abk.common.specs_summary.Scan("some/base_path", "some_file"),
            abk.common.specs_summary.Scan("some/base_path", "some_other_file"),
        ]

        # Test
        ses.scans = scan_seq
        scans = ses.scans
        assert scans[0] == scan_seq[0]
        assert scans[1] == scan_seq[1]

    def test_scans_setter_other_list(self):
        # Test
        ses = abk.common.specs_summary.Session("some_base/path", "test")
        with pytest.raises(
            TypeError, match=r"Field `Scans` must be a list of Scan objects"
        ):
            ses.scans = [0]

    def test_scans_setter_other(self):
        # Test
        ses = abk.common.specs_summary.Session("some_base/path", "test")
        with pytest.raises(
            TypeError, match=r"Field `Scans` must be a list of Scan objects"
        ):
            ses.scans = 0

    # TODO write test
    def test_datatypes(self):
        pass

    def test_datatypes_setter_str(self):
        # Setup
        ses = abk.common.specs_summary.Session("some_base/path", "test")
        dat_str = [
            "anat",
            "motion",
            "some_other",
        ]

        # Test
        ses.datatypes = dat_str
        datatypes = ses.datatypes
        assert datatypes.pop("anat", None) is not None
        assert datatypes.pop("motion", None) is not None
        assert datatypes == {}

    def test_datatypes_setter_objects(self):
        # Setup
        ses = abk.common.specs_summary.Session("some_base/path", "test")
        dat_seq = [
            abk.common.specs_datatype.Datatype("some/base_path", "anat"),
            abk.common.specs_datatype.Datatype("some/base_path", "motion"),
        ]

        # Test
        ses.datatypes = dat_seq
        datatypes = ses.datatypes
        assert datatypes.pop("anat", None) == dat_seq[0]
        assert datatypes.pop("motion", None) == dat_seq[1]
        assert datatypes == {}

    def test_datatypes_setter_dict(self):
        # Setup
        ses = abk.common.specs_summary.Session("some_base/path", "test")
        dat_dict = {
            "anat": abk.common.specs_datatype.Datatype("some/base_path", "anat"),
            "motion": abk.common.specs_datatype.Datatype("some/base_path", "motion"),
        }

        # Test
        ses.datatypes = dat_dict
        datatypes = ses.datatypes
        assert datatypes == dat_dict

    def test_datatypes_setter_other_list(self):
        # Test
        ses = abk.common.specs_summary.Session("some_base/path", "test")
        with pytest.raises(
            TypeError, match=r"Field `Datatypes` must be a list of Datatype objects"
        ):
            ses.datatypes = [0]

    def test_datatypes_setter_other(self):
        # Test
        ses = abk.common.specs_summary.Session("some_base/path", "test")
        with pytest.raises(
            TypeError, match=r"Field `Datatypes` must be a list of Datatype objects"
        ):
            ses.datatypes = 0

    # TODO write test
    def test_write(self):
        pass


class TestParticipant:
    def test_attr_setting(self):
        # Setup
        args = {
            "participant_id": "test",
            "species": "homo sapiens",
            "age": 100,
            "sex": "some sex",
            "handedness": "r",
            "sessions": {
                "ses-0": abk.common.specs_summary.Session("some/base_path", "0")
            },
        }

        # Test
        part = abk.common.specs_summary.Participant("some_base/path", **args)
        assert part.root == pathlib.Path("some_base/path")
        for attr, value in args.items():
            assert getattr(part, attr) == value

    def test_phenotype_setter_mapping(self):
        # Setup
        part = abk.common.specs_summary.Participant("some_base/path", "test")
        pht_seq = [
            {"name": "test"},
            {"name": "test2"},
        ]

        # Test
        part.phenotype = pht_seq
        phenotype = part.phenotype
        assert phenotype[0].name == "test"
        assert phenotype[1].name == "test2"

    def test_phenotype_setter_objects(self):
        # Setup
        part = abk.common.specs_summary.Participant("some_base/path", "test")
        pht_seq = [
            abk.common.specs_phenotype.MeasurementTool("test"),
            abk.common.specs_phenotype.MeasurementTool("test2"),
        ]

        # Test
        part.phenotype = pht_seq
        phenotype = part.phenotype
        assert phenotype[0] == pht_seq[0]
        assert phenotype[1] == pht_seq[1]

    def test_phenotype_setter_other_list(self):
        # Test
        part = abk.common.specs_summary.Participant("some_base/path", "test")
        with pytest.raises(
            TypeError,
            match=r"Field `Phenotype` must be a list of "
            r"MeasurementTool objects or None",
        ):
            part.phenotype = [0]

    def test_phenotype_setter_other(self):
        # Test
        part = abk.common.specs_summary.Participant("some_base/path", "test")
        with pytest.raises(
            TypeError,
            match=r"Field `Phenotype` must be a list of "
            r"MeasurementTool objects or None",
        ):
            part.phenotype = 0

    # TODO write test
    def test_sessions(self):
        pass

    def test_sessions_setter_mapping(self):
        # Setup
        part = abk.common.specs_summary.Participant("some_base/path", "test")
        ses_seq = [
            {"session_id": "test"},
            {"session_id": "test2"},
        ]

        # Test
        part.sessions = ses_seq
        sessions = part.sessions
        assert sessions.pop("test", None) is not None
        assert sessions.pop("test2", None) is not None
        assert sessions == {}

    def test_sessions_setter_objects(self):
        # Setup
        part = abk.common.specs_summary.Participant("some_base/path", "test")
        ses_seq = [
            abk.common.specs_summary.Session("some_base/path", "test"),
            abk.common.specs_summary.Session("some_base/path", "test2"),
        ]

        # Test
        part.sessions = ses_seq
        sessions = part.sessions
        assert sessions["test"] == ses_seq[0]
        assert sessions["test2"] == ses_seq[1]

    def test_sessions_setter_dict(self):
        # Setup
        part = abk.common.specs_summary.Participant("some_base/path", "test")
        ses_dict = {
            "ses-test": abk.common.specs_summary.Session("some_base/path", "test"),
            "ses-test2": abk.common.specs_summary.Session("some_base/path", "test2"),
        }

        # Test
        part.sessions = ses_dict
        sessions = part.sessions
        assert sessions == ses_dict

    def test_sessions_setter_other_list(self):
        # Test
        part = abk.common.specs_summary.Participant("some_base/path", "test")
        with pytest.raises(
            TypeError, match=r"Field `Sessions` must be a list of Session objects"
        ):
            part.sessions = [0]

    def test_sessions_setter_other(self):
        # Test
        part = abk.common.specs_summary.Participant("some_base/path", "test")
        with pytest.raises(
            TypeError, match=r"Field `Sessions` must be a list of Session objects"
        ):
            part.sessions = 0

    # TODO write tests
    def test_list_sessions(self):
        pass

    def test_write(self):
        pass


# TODO write tests
class TestGetSessionsFromFiles:
    def test_no_tsv(self, tmp_root):
        pass

    def test_tsv(self, tmp_root):
        pass

    def test_no_session_id(self, tmp_root):
        pass


# TODO write tests
class TestGetScansFromFiles:
    pass


# TODO write tests
class TestGetScansFromExportedFiles:
    def test_exported_files(self, tmp_root):
        # TODO create some valid and invalid files
        # and see if only the valid ones appear
        pass
