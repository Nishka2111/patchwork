import io, zipfile
import stat
import pytest
from ingestion.zip_handler import safe_extract_zip, UnsafeArchiveError
from ingestion.chunker import chunk_source
from ingestion.file_filter import classify_path

def make_zip(entries):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w") as z:
        for name,content in entries: z.writestr(name,content)
    buf.seek(0); return buf

def test_zip_extract_and_traversal(tmp_path):
    archive=tmp_path/"ok.zip"; archive.write_bytes(make_zip([("repo/a.py","print(1)")]).read())
    result=safe_extract_zip(archive,tmp_path/"out",10000,10)
    assert result.paths[0].read_text()=="print(1)"
    assert result.archive_files==1 and result.excluded_files==0
    bad=tmp_path/"bad.zip"; bad.write_bytes(make_zip([("../escape.py","bad")]).read())
    with pytest.raises(UnsafeArchiveError): safe_extract_zip(bad,tmp_path/"badout",10000,10)

def test_excluded_paths_do_not_consume_processing_limit(tmp_path):
    entries=[(f"repo/node_modules/pkg/file_{n}.js","generated") for n in range(8)]
    entries += [("repo/.env.local","TOKEN=should-not-extract"),("repo/image.bin","binary")]
    entries += [("repo/src/main.py","def main(): return True")]
    archive=tmp_path/"large-tree.zip"; archive.write_bytes(make_zip(entries).read())
    result=safe_extract_zip(archive,tmp_path/"tree",10000,1,max_file_size_bytes=1000)
    assert len(result.paths)==1
    assert result.paths[0].name=="main.py"
    assert result.archive_files==11 and result.excluded_files==10

def test_processing_cap_and_uncompressed_size_still_apply(tmp_path):
    too_many=tmp_path/"too-many.zip"
    too_many.write_bytes(make_zip([("one.py","x"),("two.py","y")]).read())
    with pytest.raises(UnsafeArchiveError,match="supported files after exclusions"):
        safe_extract_zip(too_many,tmp_path/"many",10000,1)
    over_budget=tmp_path/"over-budget.zip"
    over_budget.write_bytes(make_zip([("src/main.py","x"*50)]).read())
    with pytest.raises(UnsafeArchiveError,match="uncompressed size limit"):
        safe_extract_zip(over_budget,tmp_path/"over-budget",10,1)

def test_excluded_content_does_not_use_extraction_size_budget(tmp_path):
    archive=tmp_path/"ignored-size.zip"
    archive.write_bytes(make_zip([("vendor/blob.bin","x"*5000),("src/main.py","x"*10)]).read())
    result=safe_extract_zip(archive,tmp_path/"ignored-size",10,1)
    assert len(result.paths)==1 and result.excluded_files==1

def test_symlink_inside_excluded_environment_is_skipped_but_code_symlink_is_rejected(tmp_path):
    archive=tmp_path/"venv-symlink.zip"
    info=zipfile.ZipInfo("repo/venv/bin/python3")
    info.create_system=3
    info.external_attr=(stat.S_IFLNK|0o777)<<16
    archive.write_bytes(make_zip([("repo/src/main.py","print('ok')")]).read())
    with zipfile.ZipFile(archive,"a") as z: z.writestr(info,"../../outside/python3")
    result=safe_extract_zip(archive,tmp_path/"safe",10000,10)
    assert len(result.paths)==1 and result.excluded_files==1
    assert not (tmp_path/"safe/repo/venv").exists()

    source_link=tmp_path/"source-link.zip"
    info=zipfile.ZipInfo("repo/src/link.py")
    info.create_system=3
    info.external_attr=(stat.S_IFLNK|0o777)<<16
    with zipfile.ZipFile(source_link,"w") as z: z.writestr(info,"../outside.py")
    with pytest.raises(UnsafeArchiveError,match="Symbolic links are not allowed in indexed files"):
        safe_extract_zip(source_link,tmp_path/"unsafe",10000,10)

def test_file_filter_and_ast_chunks():
    assert classify_path("pkg/node_modules/a.py")[0] is False
    assert classify_path("requirements.txt")[0:2] == (True,"Dependency/config")
    chunks=chunk_source("x.py","Python","import os\n\ndef run(x):\n    return os.path.join(x, 'a')\n")
    fn=next(x for x in chunks if x["metadata"]["function_name"]=="run")
    assert fn["metadata"]["start_line"]==3 and fn["metadata"]["end_line"]==4
    assert fn["metadata"]["content_hash"] and fn["metadata"]["chunk_type"]=="function"
