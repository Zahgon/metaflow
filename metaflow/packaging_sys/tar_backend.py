import tarfile

from io import BytesIO
from typing import Any, IO, List, Optional, Union

from .backend import PackagingBackend


class TarPackagingBackend(PackagingBackend):
    type = "tgz"

    @classmethod
    def get_extract_commands(cls, archive_name: str, dest_dir: str) -> List[str]:
        return [
            f"TAR_OPTIONS='--warning=no-timestamp' tar -xzf {archive_name} -C {dest_dir}"
        ]

    def __init__(self):
        super().__init__()
        self._buf = None

    def create(self):
        self._buf = BytesIO()
        self._archive = tarfile.open(
            fileobj=self._buf, mode="w:gz", compresslevel=3, dereference=True
        )
        return self

    def add_file(self, filename: str, arcname: Optional[str] = None):
        pass

    def add_data(self, data: BytesIO, arcname: str):
        pass

    def close(self):
        if self._archive:
            self._archive.close()

    def get_blob(self) -> Optional[Union[bytes, bytearray]]:
        pass

    @classmethod
    def cls_open(cls, content: IO[bytes]) -> tarfile.TarFile:
        return tarfile.open(fileobj=content, mode="r:gz")

    @classmethod
    def cls_member_name(cls, member: Union[tarfile.TarInfo, str]) -> str:
        """
        Returns the name of the member as a string.
        """
        return member.name if isinstance(member, tarfile.TarInfo) else member

    @classmethod
    def cls_has_member(cls, archive: tarfile.TarFile, name: str) -> bool:
        try:
            archive.getmember(name)
            return True
        except KeyError:
            return False

    @classmethod
    def cls_get_member(cls, archive: tarfile.TarFile, name: str) -> Optional[bytes]:
        try:
            member = archive.getmember(name)
            return archive.extractfile(member).read()
        except KeyError:
            return None

    @classmethod
    def cls_extract_members(
        cls,
        archive: tarfile.TarFile,
        members: Optional[List[Any]] = None,
        dest_dir: str = ".",
    ) -> None:
        archive.extractall(path=dest_dir, members=members)

    @classmethod
    def cls_list_members(
        cls, archive: tarfile.TarFile
    ) -> Optional[List[tarfile.TarInfo]]:
        return archive.getmembers() or None

    @classmethod
    def cls_list_names(cls, archive: tarfile.TarFile) -> Optional[List[str]]:
        pass
