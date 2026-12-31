from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import stat
import unittest
import warnings
from zipfile import ZipFile, ZipInfo, ZIP_STORED, ZIP_DEFLATED, ZIP_BZIP2

from examples.safe_archive import (
    validate_archive, ArchiveRejected, Member, MAX_ARCHIVE, MAX_MEMBER,
    MAX_TOTAL, MAX_FILES, _check_entries,
)


def pack(entries, compress=ZIP_DEFLATED, comment=b""):
    output = BytesIO()
    with ZipFile(output, "w", compression=compress) as archive:
        archive.comment = comment
        for name, data in entries:
            archive.writestr(name, data)
    return output.getvalue()


class ArchiveTest(unittest.TestCase):
    def denied(self, data, reason):
        with self.assertRaises(ArchiveRejected) as context:
            validate_archive(data)
        self.assertEqual(context.exception.reason, reason)

    def test_valid_nested_utf8_and_json_preserved(self):
        values = [("lote/nota.txt", "Ação sintética\n".encode()),
                  ("dados.json", b'{"item": 1, "ativo": true}')]
        self.assertEqual(validate_archive(pack(values)), tuple(Member(*v) for v in values))

    def test_valid_exact_expanded_limit_and_empty_text(self):
        contents = [(f"item{i}.txt", b"a" * MAX_MEMBER) for i in range(MAX_TOTAL // MAX_MEMBER)]
        contents.append(("empty.txt", b""))
        self.assertEqual(len(validate_archive(pack(contents))), len(contents))

    def test_input_limit_and_type(self):
        for data in [b"", b"a" * (MAX_ARCHIVE + 1), bytearray(b"abc"), "text"]:
            with self.subTest(type=type(data), size=len(data)):
                self.denied(data, "tamanho_entrada")

    def test_file_count(self):
        self.denied(pack([]), "quantidade")
        contents = [(f"item{i}.txt", b"a") for i in range(MAX_FILES)]
        self.assertEqual(len(validate_archive(pack(contents))), MAX_FILES)
        self.denied(pack(contents + [("extra.txt", b"b")]), "quantidade")

    def test_canonical_name_policy(self):
        names = ("/nota.txt", "pasta//nota.txt", "pasta/./nota.txt", "pasta/../nota.txt",
                 "pasta\\nota.txt", "Nota.txt", "ação.txt", "pasta/nota.TXT", "nota.csv",
                 "nota final.txt", "pasta:/nota.txt", "con.txt", "abc/lpt1/nota.txt",
                 "a/b/c/d/e.txt", "diretorio/")
        for name in names:
            with self.subTest(name=name):
                self.denied(pack([(name, b"dado ficticio")]), "nome")

    def test_regular_only_reject_symlink_special_and_dos_attributes(self):
        entries = [(3, stat.S_IFLNK << 16), (3, stat.S_IFIFO << 16),
                   (0, 0x10), (0, 0x400)]
        for system, attr in entries:
            info = ZipInfo("nota.txt")
            info.create_system = system
            info.external_attr = attr
            with self.subTest(system=system, attr=attr):
                self.denied(pack([(info, b"dado ficticio")]), "tipo")

    def test_duplicate_canonical_name(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            blob = pack([("nota.txt", b"a"), ("nota.txt", b"b")])
        self.denied(blob, "duplicado")

    def test_compression_profile(self):
        for codec in (ZIP_STORED, ZIP_DEFLATED):
            self.assertEqual(validate_archive(pack([("nota.txt", b"c")], codec))[0].data, b"c")
        self.denied(pack([("nota.txt", b"c")], ZIP_BZIP2), "formato")

    def test_expanded_file_limit(self):
        self.denied(pack([("nota.txt", b"a" * (MAX_MEMBER + 1))]), "tamanho_item")

    def test_expanded_aggregate_limit(self):
        contents = [(f"item{i}.txt", b"a" * MAX_MEMBER) for i in range(MAX_TOTAL // MAX_MEMBER)]
        contents.append(("maior.txt", b"a"))
        self.denied(pack(contents), "tamanho_lote")

    def test_comment_profile(self):
        self.denied(pack([("nota.txt", b"a")], comment=b"notas"), "metadados")
        info = ZipInfo("nota.txt")
        info.comment = b"notas"
        self.denied(pack([(info, b"a")]), "metadados")

    def test_encoding_and_control(self):
        self.denied(pack([("nota.txt", b"\xff")]), "conteudo_invalido")
        self.denied(pack([("nota.txt", b"nota\x00")]), "texto_controle")

    def test_json_policy(self):
        for data, reason in [(b'{"item":', "conteudo_invalido"),
                             (b'{"x":1,"x":2}', "json_chave_repetida"),
                             (b'{"x":NaN}', "json_constante_invalida")]:
            with self.subTest(data=data):
                self.denied(pack([("dados.json", data)]), reason)

    def test_bad_or_truncated_zip(self):
        self.denied(b"texto", "zip_invalido")
        self.denied(pack([("nota.txt", b"nota")])[:-8], "zip_invalido")

    def test_integrity_crc_and_no_partial_late_failure(self):
        blob = pack([("primeiro.txt", b"ficticio"),
                     ("depois.txt", b"MARCADOR-SINTETICO")], ZIP_STORED)
        self.assertEqual(len(validate_archive(blob)), 2)
        corrupted = blob.replace(b"MARCADOR-SINTETICO", b"MARCADOR-SINTETICX", 1)
        self.denied(corrupted, "zip_invalido")
        self.denied(pack([("primeiro.txt", b"ficticio"),
                          ("depois.json", b'{"mal":')]), "conteudo_invalido")
        # Outra solicitação não herda estado ou algum membro dessa falha.
        self.assertEqual(validate_archive(pack([("novo.txt", b"novo")])),
                         (Member("novo.txt", b"novo"),))

    def test_parallel_batches_do_not_share_staging(self):
        def run(i):
            value = str(i).encode()
            return validate_archive(pack([("mesmo.txt", value)]))
        with ThreadPoolExecutor(max_workers=3) as pool:
            self.assertEqual(list(pool.map(run, range(6))),
                             [(Member("mesmo.txt", str(i).encode()),) for i in range(6)])

    def test_encrypted_flag_rejected_in_metadata_profile(self):
        info=ZipInfo("nota.txt")
        info.flag_bits=1
        with self.assertRaises(ArchiveRejected) as result:
            _check_entries([info])
        self.assertEqual(result.exception.reason,"formato")

    def test_optional_extra_metadata_rejected(self):
        info=ZipInfo("nota.txt")
        info.extra=b"\x99\x99\x00\x00"
        self.denied(pack([(info,b"synthetic")]),"metadados")
