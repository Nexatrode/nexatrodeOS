/* SPDX-License-Identifier: BSD-2-Clause */
#include <LibCore/File.h>
#include <LibFileSystem/FileSystem.h>
#include <LibCore/MappedFile.h>
#include <errno.h>
#include <sys/mman.h>
namespace FileSystem {
bool exists(StringView){errno=EACCES;return false;}
bool is_directory(StringView){errno=EACCES;return false;}
}
namespace Core {
ErrorOr<NonnullOwnPtr<File>> File::open(StringView,OpenMode,mode_t){return Error::from_errno(EACCES);}
ErrorOr<ByteBuffer> File::read_until_eof(size_t){return Error::from_errno(EACCES);}
void File::close(){m_fd=-1;m_mode=OpenMode::NotOpen;}
MappedFile::~MappedFile(){VERIFY(munmap(m_mapping,m_mapping_size)==0);}
}
