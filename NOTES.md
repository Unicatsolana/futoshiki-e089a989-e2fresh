# Futoshiki Blitz — fresh build e2

Slug: u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989, paid 3.
Dibaca sebelum kode: https://make.fun/skill.md, RULES.txt kit (2x),
competition.yaml kit (2x).

## Scoring verbatim (RULES.txt, "How entries are scored: Fastest")

> make.fun wrote hidden tests from the brief and sealed them for this bounty alone. Each entry runs once per test case: it reads the case from /input/<id>.in and writes its answer to /output/<id>.out within the case's time cap. The dev phase runs the public examples; the final phase runs the hidden tests.
>
> An entry must pass every hidden test written from this brief; among those that do, the least CPU time over repeated timed runs, net of the null-entry control (a do-nothing entry timed beside them), wins, in one language, and a later entry passes an earlier entry only if faster at 95% confidence.
>
> Every entry is in one language with a repo of at most 1 MiB, to bound lookup tables.
>
> Each entrant's latest entry counts, or the one it picked before the deadline.

Fakta penilaian lain dari RULES.txt/competition.yaml:
- Tipe: fastest / least CPU time (cpu_us, trimmed mean), lower is better.
  Gate: pass semua case; satu case gagal = di bawah semua yang pass, tanpa prize.
- Cap 1,9 detik wall per case, Python start ikut dihitung. 1 CPU, 1024 MB,
  Python 3.13 `python3 -P -s main.py`, stdlib saja, repo <= 1 MiB.
- Dev: 3 contoh publik (1 + 9 + 31 puzzle). Final: 10 file hidden,
  ~8-32 puzzle/file, N 4-8, inequality hanya antar sel bersebelahan,
  tiap puzzle solusi unik, kebanyakan clue minimal (tidak bisa dikurangi).
- Tiap file hidden punya >=2 puzzle 8x8 yang masih butuh tebakan sesudah
  deduksi referensi + probing, dan plain backtracking >1 juta tries di sana.
- Angka referensi RULES: referensi sweep-propagation 1,68 dtk CPU total
  10 file hidden (null 0,25); queue-driven propagation + MRV 0,92 dtk;
  recompute-candidates tanpa bound inequality kosong lewat cap 9/10 file;
  plain backtracking lewat cap 10/10 file.
- Timing final: 1 warmup + 5 ronde, trim 1 terendah+1 tertinggi,
  net median null entry; finalis (paid 3 + 2) playoff 1 ronde.
  Board dev: 3 run, median, net null; probe <20 tick -> amplifikasi 100x.

## Tiga penentu skor terbesar (urut)

1. Jumlah node search. Puzzle clue-minimal 8x8 yang butuh tebakan adalah
   pembeda: plain/recompute meledak lewat cap, propagation memangkasnya
   ke orde milidetik. Satu tebakan salah yang dalam bisa lebih mahal dari
   seluruh sisa puzzle. Penentunya kekuatan deduksi sebelum/selama branch
   (bound inequality lewat sel kosong, singleton row/col, hidden single)
   dan pilihan sel branch (MRV).
2. Biaya Python per langkah propagation. Di skala board puluhan ms untuk
   puluhan puzzle, loop Python per sel/peer adalah biayanya sendiri:
   sweep semua sel berulang (referensi 1,68 dtk) kalah dari queue-driven
   (0,92 dtk) dengan deduksi yang sama. Struktur data harus bikin kerja
   sebanding perubahan domain saja, bukan ukuran grid x putaran.
3. Biaya tetap per run/puzzle: parse input, bangun struktur per puzzle,
   tulis output, import. Net null-entry membuang start interpreter, tapi
   parse+setup+output tetap dihitung di tiap file; di file kecil
   (dev 41 puzzle total) ini porsi yang terasa. Harus C-speed
   (split/map int, join) dan struktur per-N di-cache antar puzzle,
   bukan dibangun ulang.

## Bedah board server (dari parent, bukan lokal)

- Leader: 22,1 ms.
- Cutoff paid3: 29,9 ms.
- Rank 4: 30,0 ms (0,1 ms di bawah cutoff: paid3 rapuh, cutoff akan naik).
- Entry kita e1: not_timed, cpu kosong, unranked. Tidak ada posisi paid
  yang hilang; belum ada angka board kita sama sekali = belum terbukti.
- Jarak leader ke cutoff cuma 7,8 ms; target bukan 29,9 melainkan
  jauh di bawah 22,1, karena cutoff bergerak naik dekat deadline dan
  margin tipis bukan aman. Tanggungan: leader 22,1 / cutoff 29,9 lawan
  target struktur jauh di bawah leader; hanya angka board sesudah submit
  yang membuktikan, angka lokal hanya cek valid.

## Satu perubahan struktur menyerang bottleneck terbesar

Bottleneck = node search x biaya propagation per node (penentu 1+2).
Struktur: domain bitmask per sel + queue propagation hanya untuk sel yang
domainnya menyusut (singleton menghapus bit dari peer row/col; inequality
mendorong bound min/max lewat sel kosong), ditambah hidden-single scan
per unit (row/col) saat queue kosong sebelum branch, lalu branch MRV
dengan copy list domain. Ini menyerang dua sisi sekaligus: hidden single
memangkas node yang tidak dilihat singleton/bound saja, queue bikin
biaya sebanding perubahan, bukan sweep grid. Bound awal dari rantai
inequality terpanjang (lo/hi per sel) memangkas domain sebelum search
mulai, terutama puzzle banyak inequality sedikit given.

Yang sengaja tidak dipakai: probing penuh (mahal per node, RULES bilang
tetap butuh tebakan), permutasi baris (40320 perm untuk N=8, filter di
Python lebih mahal dari domain sel), tabel lookup besar (cap repo 1 MiB).

## Build final (main.py)

- Domain bitmask per sel, bit 256 = singleton sudah di-push (skip murah).
- Queue propagation indeks (tanpa pop/changed-list): singleton menghapus
  bit dari peer row/col; bound inequality lewat sel kosong memakai tabel
  mask terindeks domain utuh (gt_dom/lt_dom), bukan bit_length per langkah.
- Hidden single hanya di unit kotor (row/col yang domainnya berubah sejak
  scan terakhir); nilai yang hilang dari unit (seen != full) atau hidden
  single tanpa sel langsung membunuh branch.
- Bound awal rantai inequality terpanjang; struktur per-N di-cache antar
  puzzle dalam satu file; parse map(int, split), output join via tabel.
- Branch MRV, tie-break degree inequality terbanyak, nilai terbesar dulu.
  Catatan jujur: urutan nilai desc dipilih dari contoh publik; distribusi
  puzzle simetris terhadap pembalikan nilai, jadi di hidden test
  ekspektasinya setara asc — bukan keunggulan struktur, dan angka board
  dev yang bagus karenanya jangan dibaca sebagai bukti final.
- Varian yang dites dan ditolak (node di contoh publik): tanpa hidden
  single (node meledak), naked pair / hidden pair / Regin all-different
  (node turun sedikit atau naik, biaya per node naik), probing penuh
  (mahal), restart asc/desc beranggaran node (hemat node kecil, kompleksitas
  dan risiko ekor hidden tidak sebanding untuk build ini).
- Cek valid: 3 contoh publik cocok token-per-token dengan reference,
  sample brief lewat stdin cocok, 300 puzzle Latin acak N=4-8 (given +
  inequality acak) semua solusi memenuhi row/col/given/inequality,
  dua run p1-practice byte-identik.
- grade-local kit dicoba: terhalang lokal tidak ada python3.13 (hanya
  3.12.3) dan tidak ada docker; kit terverifikasi 17 file sebelum berhenti.
  Kode hanya memakai fitur <=3.10 (int.bit_count), jadi risiko versi kecil,
  tapi grade-local resmi belum jalan — parent yang menjalankan saat submit.
