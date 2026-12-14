"""Verify PDK inputs and optionally fetch or compile a minimal external install."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess

REVISION = "e73adb4045731ddec21634146d536380057f6a26"
ROOT = "https://raw.githubusercontent.com/IHP-GmbH/IHP-Open-PDK/"+REVISION
FILES = {
    "ihp-sg13g2/libs.tech/ngspice/models/sg13g2_hbt_stat.lib":
        "badafaca780a89ab2a7a2ebb4b3e04d0f482e0f52f6c6677f29c419fd99fccc2",
    "ihp-sg13g2/libs.tech/ngspice/models/sg13g2_moslv_stat.lib":
        "8d807e0ae41be381e655bf51f0eecf72269c8eaa022a2da59a1c90b0772e229a",
    "LICENSE":
        "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4",
    "ihp-sg13g2/libs.tech/ngspice/models/cornerMOSlv.lib":
        "03d505847c880d233b341be115a1e5460edf4d8e9b3e8a7df791a52fa4455d67",
    "ihp-sg13g2/libs.tech/ngspice/models/sg13g2_moslv_mod.lib":
        "84ec57080b9dd4666417f05db6f7b34c8dd3f12118929f9b308018613bece16e",
    "ihp-sg13g2/libs.tech/ngspice/models/sg13g2_moslv_parm.lib":
        "cbf10b8453a18bb70b8ad0d6e40faa0937338e699b5460947a94900db6c92a6e",
    "ihp-sg13g2/libs.tech/ngspice/models/sg13g2_moslv_mismatch.lib":
        "2d3251e2d42eadb0f8af152a4915fdc60a68bceb95a2d17a52f90cfb34b7e63e",
    "ihp-sg13g2/libs.tech/ngspice/models/sg13g2_moslv_mod_mismatch.lib":
        "fac66b4344da4e31dece9a95c32d7af5aac7b40a60b4e029201e1904fb4e8acd",
    "ihp-sg13g2/libs.tech/ngspice/models/cornerHBT.lib":
        "b907e1b9681d4ca389e511525dda0babe4193e9893d1ba07fad5751e6a08eddd",
    "ihp-sg13g2/libs.tech/ngspice/models/sg13g2_hbt_mod.lib":
        "370f15b1a125a58cc44964cc7291f7d018e7b74c6731bd332a00fab53f94503d",
    "ihp-sg13g2/libs.tech/verilog-a/psp103/Common103_macrodefs.include":
        "14fb6781da0b440a7627aa605c3c59fbf9f755c8eca2b641765bb8d6248029e7",
    "ihp-sg13g2/libs.tech/verilog-a/psp103/JUNCAP200_InitModel.include":
        "335c2b2e8d1ffc9a9c7d820cbe82308e4a91894455f6bbae0e62cdfa9049c690",
    "ihp-sg13g2/libs.tech/verilog-a/psp103/JUNCAP200_macrodefs.include":
        "00d5153fe0a5f1da6523e67354e05c1ae08db2196bf711534fe44b65fb907b65",
    "ihp-sg13g2/libs.tech/verilog-a/psp103/JUNCAP200_parlist.include":
        "d4350de852c966098f74adbd24f70b3e2ed8fec87c7f7d3569ee18168ece5901",
    "ihp-sg13g2/libs.tech/verilog-a/psp103/JUNCAP200_varlist.include":
        "ee30317a2f4a03bfb6bdca471d72feacfa02d5f7cce664fe6ede99482fed37e7",
    "ihp-sg13g2/libs.tech/verilog-a/psp103/PSP103_macrodefs.include":
        "fcb3d0830353c28710645cd28c9caf7610ebc0a05ed1ef89e0ef3e0799581d2b",
    "ihp-sg13g2/libs.tech/verilog-a/psp103/PSP103_module.include":
        "1a37803aea033a823a472d13c9a4fcd98fd8c0e069d8b95474e01a49647cc069",
    "ihp-sg13g2/libs.tech/verilog-a/psp103/PSP103_nqs_macrodefs.include":
        "d4e44d3c8634ce08502f9b25b4f6a56fbe75ce5b8a7d7be987af535b83f16746",
    "ihp-sg13g2/libs.tech/verilog-a/psp103/PSP103_parlist.include":
        "7adbc8e7010fdc6b9c906dace441f2a443c4079693733387dad0d3e3a737ec6f",
    "ihp-sg13g2/libs.tech/verilog-a/psp103/PSP103_scaling.include":
        "1a560ceffd722940f3aa67d64bcfc8f7925d4aa55a0c2caf0c933cf7a47dd54b",
    "ihp-sg13g2/libs.tech/verilog-a/psp103/psp103.va":
        "9bab5086f8e203a820043538ede898d0812d07371b1aa6f081d806aaad95cd50",
    "ihp-sg13g2/libs.tech/verilog-a/psp103/psp103_nqs.va":
        "084ca6b4932a7db2717e7143345c9a9ff1bd62a1fb0db9af3100f7428aba91dd",
}


def verify(root, fetch=False):
    for name, expected in FILES.items():
        target = root/name
        if fetch and not target.exists():
            data = subprocess.check_output(["curl", "-fsSL", "--retry", "2", ROOT+"/"+name])
            if sha256(data).hexdigest() != expected:
                raise ValueError(f"download hash mismatch for {name}")
            target.parent.mkdir(exist_ok=True, parents=True)
            with target.open("xb") as handle:
                handle.write(data)
        if sha256(target.read_bytes()).hexdigest() != expected:
            raise ValueError(f"input hash mismatch for {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="external IHP-Open-PDK directory")
    parser.add_argument("--fetch", action="store_true", help="fetch missing files via curl")
    parser.add_argument("--compile", action="store_true", help="build two OSDI libraries with openvaf-r")
    args = parser.parse_args()
    root = args.root.resolve()
    if root.is_relative_to(Path(__file__).resolve().parents[1]):
        parser.error("keep third-party kit files outside this checkout")
    verify(root, args.fetch)
    print("Verified SG13G2 inputs at", REVISION)
    if args.compile:
        tech = root/"ihp-sg13g2"/"libs.tech"
        out = tech/"ngspice"/"osdi"
        out.mkdir(exist_ok=True)
        for name in ("psp103", "psp103_nqs"):
            binary = out/(name+".osdi")
            if binary.exists():
                raise FileExistsError(f"{name}.osdi already exists")
            subprocess.run(["openvaf-r", "-D__NGSPICE__", "--target_cpu", "generic",
                            "-o", "../ngspice/osdi/"+binary.name, f"psp103/{name}.va"],
                           cwd=tech/"verilog-a", check=True)
            print(name, sha256(binary.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
