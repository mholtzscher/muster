#define _GNU_SOURCE
#include <errno.h>
#include <stdio.h>
#if defined(__linux__)
#include <linux/fs.h>
#include <sys/syscall.h>
#endif

#include <dirent.h>
#include <fcntl.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

static int matches(int parent, const char *name, int fd) {
    struct stat pinned, entry;
    return fstat(fd, &pinned) == 0 && S_ISDIR(pinned.st_mode) &&
           fstatat(parent, name, &entry, AT_SYMLINK_NOFOLLOW) == 0 &&
           entry.st_dev == pinned.st_dev && entry.st_ino == pinned.st_ino;
}

// Walk only opened directories, never following checkout symlinks. Leave a
// remnant on an unexpected mount, excessive depth or directory substitution.
static int empty_stage(int fd, dev_t device, unsigned depth) {
    if (depth > 256) return ELOOP;
    int scan = openat(fd, ".", O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    if (scan < 0) return errno;
    DIR *dir = fdopendir(scan);
    if (!dir) {
        int error = errno;
        close(scan);
        return error;
    }
    int error = 0;
    for (;;) {
        errno = 0;
        struct dirent *entry = readdir(dir);
        if (!entry) { error = errno; break; }
        const char *name = entry->d_name;
        if (!strcmp(name, ".") || !strcmp(name, "..")) continue;
        struct stat st;
        if (fstatat(fd, name, &st, AT_SYMLINK_NOFOLLOW)) { error = errno; break; }
        if (st.st_dev != device) { error = EXDEV; break; }
        if (S_ISDIR(st.st_mode)) {
            int child = openat(fd, name, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
            if (child < 0) { error = errno; break; }
            struct stat opened;
            if (fstat(child, &opened) || opened.st_dev != device || opened.st_ino != st.st_ino)
                error = EIO;
            else
                error = empty_stage(child, device, depth + 1);
            if (!error && !matches(fd, name, child)) error = EIO;
            if (!error && unlinkat(fd, name, AT_REMOVEDIR)) error = errno;
            close(child);
        } else if (unlinkat(fd, name, 0)) {
            error = errno;
        }
        if (error) break;
    }
    closedir(dir);
    return error;
}

int reposync_publish(int parent_fd, int stage_fd, const char *parent,
                     const char *staging_name, const char *final_name) {
    if (!*staging_name || strchr(staging_name, '/') || strchr(final_name, '/') ||
        !strcmp(staging_name, ".") || !strcmp(staging_name, "..") ||
        !strcmp(final_name, ".") || !strcmp(final_name, "..")) return EIO;
    if (!matches(AT_FDCWD, parent, parent_fd) ||
        !matches(parent_fd, staging_name, stage_fd)) return EIO;

    // An empty destination is reserved for discarding an unpublished stage.
    if (!*final_name) {
        struct stat st;
        if (strncmp(staging_name, ".reposync+", 10) || fstat(stage_fd, &st)) return EIO;
        int error = empty_stage(stage_fd, st.st_dev, 0);
        if (error) return error;
        if (!matches(parent_fd, staging_name, stage_fd)) return EIO;
        return unlinkat(parent_fd, staging_name, AT_REMOVEDIR) == 0 ? 0 : errno;
    }
#if defined(__linux__) && defined(SYS_renameat2) && defined(RENAME_NOREPLACE)
    return syscall(SYS_renameat2, parent_fd, staging_name, parent_fd, final_name,
                   RENAME_NOREPLACE) == 0 ? 0 : errno;
#elif defined(__APPLE__) && defined(RENAME_EXCL)
    if (renameatx_np(parent_fd, staging_name, parent_fd, final_name, RENAME_EXCL) == 0)
        return 0;
    int error = errno;
    return error == EOPNOTSUPP ? ENOTSUP : error;
#else
    (void)parent_fd;
    (void)staging_name;
    (void)final_name;
    return ENOSYS;
#endif
}
