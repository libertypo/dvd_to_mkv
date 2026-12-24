import unittest
from dataclasses import replace
from unittest.mock import patch

from dvdvideo.gui_listing import parse_dvd_streams
from dvdvideo.gui_operation_controller import (
    OperationInputs,
    dvd_batch_inputs_match,
    dvd_output_path,
)
from dvdvideo.gui_operations import (
    OperationHooks,
    OperationRequest,
    OperationResult,
    OutputSpec,
    prepare_dvd_batch,
)
from dvdvideo.gui_preferences import Profile
from dvdvideo.gui_support import ManagedProcess


class DvdOutputFieldsTest(unittest.TestCase):
    def setUp(self):
        self.inputs = OperationInputs(
            script_path="/script",
            source="/disc.iso",
            is_bluray=False,
            detecting=False,
            generation=1,
            preferences=None,
            output_path="/tmp/output",
            output_format="auto",
            output_name="Movie",
            minimum_minutes=0,
            selected=("0",),
        )

    def test_output_combines_directory_and_filename(self):
        self.assertEqual(dvd_output_path(self.inputs), "/tmp/output/Movie.mkv")
        self.assertEqual(
            dvd_output_path(replace(self.inputs, output_path="")), "Movie.mkv"
        )

    def test_invalid_filenames_are_rejected(self):
        for name in ("", "../escape", "Movie.mkv", "Movie.m2ts", "a" * 161):
            with self.subTest(name=name), self.assertRaises(ValueError):
                dvd_output_path(replace(self.inputs, output_name=name))

    def test_filename_change_invalidates_prepared_batch(self):
        self.assertTrue(dvd_batch_inputs_match(self.inputs, self.inputs))
        self.assertFalse(dvd_batch_inputs_match(
            self.inputs, replace(self.inputs, output_name="Different")
        ))

    def test_batch_uses_filename_as_base_for_title_suffix(self):
        listing = parse_dvd_streams(
            "INDEX\tTYPE\tCODEC\tPROFILE\tCH\tLAYOUT\tLANG\tTITLE\n"
            "0\tvideo\tmpeg2video\t\t\t\t\t\n"
            "1\taudio\tac3\t\t2\tstereo\teng\t\n"
        )
        request = OperationRequest(
            command=(), script_path="/script", source="/disc.iso",
            is_bluray=False, collect=False,
            output=OutputSpec(dvd_output_path(self.inputs), False, "", (), ()),
        )
        hooks = OperationHooks(
            log=lambda _message: None, queue_log=lambda _message: None,
            exclude_device=lambda _path: None, preview_started=lambda: None,
            copy_started=lambda: None, output_changed=lambda _path: None,
        )

        def execute(request, _operation, _hooks):
            return OperationResult(
                "Completed", listing=listing if request.output is None else None
            )

        with patch("dvdvideo.gui_operations.execute_operation", side_effect=execute):
            result = prepare_dvd_batch(
                request, ("1", "12"), Profile(audio_languages=("eng",)),
                ManagedProcess(), hooks,
            )
        self.assertEqual(
            [job.output for job in result.batch_jobs],
            ["/tmp/output/Movie-title-01.mkv", "/tmp/output/Movie-title-12.mkv"],
        )


if __name__ == "__main__":
    unittest.main()
