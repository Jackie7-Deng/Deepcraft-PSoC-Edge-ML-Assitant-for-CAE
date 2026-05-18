from __future__ import annotations

import argparse
import csv
import json
import shutil
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create a filtered Pascal VOC subset for a selected class list."
    )
    parser.add_argument("--source-root", required=True, help="Path to the source VOC root.")
    parser.add_argument("--output-root", required=True, help="Path to the output subset root.")
    parser.add_argument(
        "--classes",
        required=True,
        help="Comma-separated class list in the desired output order.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Delete the output directory first if it already exists.",
    )
    return parser.parse_args()


def read_split_ids(split_path: Path) -> list[str]:
    return [line.strip() for line in split_path.read_text(encoding="utf-8").splitlines() if line.strip()]


def ensure_output_layout(output_root: Path) -> None:
    (output_root / "Annotations").mkdir(parents=True, exist_ok=True)
    (output_root / "JPEGImages").mkdir(parents=True, exist_ok=True)
    (output_root / "ImageSets" / "Main").mkdir(parents=True, exist_ok=True)


def main() -> int:
    args = parse_args()
    source_root = Path(args.source_root).resolve()
    output_root = Path(args.output_root).resolve()

    keep_classes = [item.strip() for item in args.classes.split(",") if item.strip()]
    if not keep_classes:
        raise ValueError("At least one class must be provided.")
    if len(keep_classes) != len(set(keep_classes)):
        raise ValueError("Duplicate classes are not allowed.")

    annotations_dir = source_root / "Annotations"
    images_dir = source_root / "JPEGImages"
    split_dir = source_root / "ImageSets" / "Main"

    if not annotations_dir.is_dir():
        raise FileNotFoundError(f"Missing annotations directory: {annotations_dir}")
    if not images_dir.is_dir():
        raise FileNotFoundError(f"Missing image directory: {images_dir}")

    if output_root.exists():
        if not args.overwrite:
            raise FileExistsError(
                f"Output already exists: {output_root}. Re-run with --overwrite to replace it."
            )
        shutil.rmtree(output_root)

    ensure_output_layout(output_root)

    split_files = {}
    for name in ("train.txt", "val.txt", "trainval.txt", "test.txt"):
        path = split_dir / name
        if path.exists():
            split_files[name] = read_split_ids(path)

    primary_split = {}
    for image_id in split_files.get("train.txt", []):
        primary_split[image_id] = "train"
    for image_id in split_files.get("val.txt", []):
        primary_split[image_id] = "val"
    for image_id in split_files.get("test.txt", []):
        primary_split[image_id] = "test"

    keep_set = set(keep_classes)
    kept_image_ids: set[str] = set()
    kept_object_counts = Counter()
    kept_image_counts = Counter()
    removed_object_counts = Counter()
    dropped_image_ids = []
    manifest_rows = []
    pure_images = 0
    mixed_images = 0

    for xml_path in sorted(annotations_dir.glob("*.xml")):
        tree = ET.parse(xml_path)
        root = tree.getroot()
        filename = root.findtext("filename")
        if not filename:
            raise ValueError(f"Missing filename in {xml_path}")

        objects = list(root.findall("object"))
        original_names = [obj.findtext("name", "").strip() for obj in objects]
        kept_names = [name for name in original_names if name in keep_set]
        removed_names = [name for name in original_names if name not in keep_set]

        if not kept_names:
            dropped_image_ids.append(xml_path.stem)
            continue

        if removed_names:
            mixed_images += 1
        else:
            pure_images += 1

        for obj in objects:
            name = obj.findtext("name", "").strip()
            if name not in keep_set:
                removed_object_counts[name] += 1
                root.remove(obj)
            else:
                kept_object_counts[name] += 1

        for class_name in set(kept_names):
            kept_image_counts[class_name] += 1

        image_id = xml_path.stem
        kept_image_ids.add(image_id)

        folder = root.find("folder")
        if folder is not None:
            folder.text = output_root.name

        ET.indent(tree, space="\t")
        tree.write(output_root / "Annotations" / xml_path.name, encoding="utf-8")

        source_image = images_dir / filename
        if not source_image.exists():
            raise FileNotFoundError(f"Missing image file: {source_image}")
        shutil.copy2(source_image, output_root / "JPEGImages" / filename)

        manifest_rows.append(
            {
                "image_id": image_id,
                "split": primary_split.get(image_id, "unspecified"),
                "kept_box_count": len(kept_names),
                "removed_box_count": len(removed_names),
                "kept_classes": "|".join(sorted(set(kept_names))),
                "removed_classes": "|".join(sorted(set(removed_names))),
            }
        )

    output_split_dir = output_root / "ImageSets" / "Main"
    split_counts = {}
    for name, ids in split_files.items():
        filtered_ids = [image_id for image_id in ids if image_id in kept_image_ids]
        (output_split_dir / name).write_text(
            "\n".join(filtered_ids) + ("\n" if filtered_ids else ""),
            encoding="utf-8",
        )
        split_counts[name] = len(filtered_ids)

    if "trainval.txt" not in split_files and {"train.txt", "val.txt"}.issubset(split_files):
        merged_ids = [*split_files["train.txt"], *split_files["val.txt"]]
        filtered_ids = [image_id for image_id in merged_ids if image_id in kept_image_ids]
        (output_split_dir / "trainval.txt").write_text(
            "\n".join(filtered_ids) + ("\n" if filtered_ids else ""),
            encoding="utf-8",
        )
        split_counts["trainval.txt"] = len(filtered_ids)

    (output_root / "labels.txt").write_text("\n".join(keep_classes) + "\n", encoding="utf-8")
    (output_root / "dropped_images.txt").write_text(
        "\n".join(dropped_image_ids) + ("\n" if dropped_image_ids else ""),
        encoding="utf-8",
    )

    with (output_root / "manifest.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "image_id",
                "split",
                "kept_box_count",
                "removed_box_count",
                "kept_classes",
                "removed_classes",
            ],
        )
        writer.writeheader()
        writer.writerows(manifest_rows)

    summary = {
        "source_root": str(source_root),
        "output_root": str(output_root),
        "selected_classes": keep_classes,
        "total_source_annotations": len(list(annotations_dir.glob("*.xml"))),
        "kept_images": len(kept_image_ids),
        "dropped_images_without_target_classes": len(dropped_image_ids),
        "pure_images": pure_images,
        "mixed_images": mixed_images,
        "kept_object_counts": dict(kept_object_counts),
        "kept_image_counts": dict(kept_image_counts),
        "removed_object_counts": dict(removed_object_counts),
        "split_counts": split_counts,
    }

    (output_root / "subset_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
