# GitHub LFS purge request

Repository: `davidowens1513/OpenBareMap`

Status: submitted to GitHub Support on 6 December 2026

Ticket: [#5107894](https://support.github.com/ticket/personal/0/5107894) — open,
normal priority

On 6 December 2026, every retained branch and tag was rewritten with
`git-filter-repo` to remove all Git LFS pointer paths. The two existing remote
branches and both tags were force-updated after verification. A fresh mirror of
the rewritten refs reports zero LFS-tracked files and no reachable LFS pointer
blobs.

Before the rewrite, the repository referenced 1,002 unique historical LFS
objects totalling 65,332,811,421 bytes. Please permanently purge all orphaned
Git LFS objects associated with this repository so they no longer count toward
storage usage. No LFS objects need to be retained.

The old and filtered ref identifiers, tool version, backup location and path
count are recorded in `maintenance/lfs-history-rewrite-2026-12-06.json`.
