import asyncio
import os
import json
from pathlib import Path
import unstructured_client
from unstructured_client.models import operations, shared

from dotenv import load_dotenv
load_dotenv()

client = unstructured_client.UnstructuredClient(
    api_key_auth=os.getenv("UNSTRUCTURED_API_KEY")
)

def partition_pdf(filename: str):
    filename = Path(filename)

    output_dir = Path("parsed_output")
    output_dir.mkdir(exist_ok=True)

    output_file = output_dir / f"{filename.stem}_elements.json"

    # ✅ Cache check
    if output_file.exists():
        with open(output_file, "r") as f:
            elements = json.load(f)
        print(f"✅ Loaded cached elements for {filename.name}")
        return filename, elements

    try:
        # with open(filename, "rb") as f:
        #     req = operations.PartitionRequest(
        #         partition_parameters=shared.PartitionParameters(
        #             files=shared.Files(
        #                 content=f,
        #                 file_name=filename.name,
        #             ),
        #             strategy=shared.Strategy.HI_RES,
        #             vlm_model="gpt-4o",
        #             vlm_model_provider="openai",
        #             languages=["eng"],
        #             split_pdf_page=True,
        #             split_pdf_allow_failed=True,
        #             include_orig_elements=True,
        #             split_pdf_concurrency_level=15,
        #             extract_image_block_types=["Image"],
        #             coordinates=True,
        #             pdf_infer_table_structure=True,
                
        #         ),
        #     )

        #     res = client.general.partition(request=req)

        # write_json(output_file, res.elements)

        # print(f"✅ Partitioned {filename.name} with {len(res.elements)} elements")

        # return filename, res.elements

        file_path = Path(r"C:\Users\Pramod.Pachpule\Downloads\pramod\mutimodal-rag\parsed_output\tmp9ueeqgl0_elements.json")
        # file_path = Path(r"C:\Users\Pramod.Pachpule\Downloads\pramod\mutimodal-rag\element_attention.json")
        # file_path = Path(r"C:\Users\Pramod.Pachpule\Downloads\pramod\mutimodal-rag\static\element_vlm_image.json")
        elements = read_json(file_path)
        return filename, elements

    except Exception as e:
        print(f"❌ Error processing {filename.name}: {e}")
        return filename, []


def write_json(output_file: Path, elements):
    with open(output_file, "w") as f:
        json.dump(elements, f, indent=2)


def read_json(input_file: Path):
    with open(input_file, "r") as f:
        return json.load(f)
# async def process_folder(input_dir: Path, output_dir: Path):
#     output_dir.mkdir(exist_ok=True)

#     tasks = [
#         partition_pdf(pdf)
#         for pdf in input_dir.glob("*.pdf")
#     ]

#     results = await asyncio.gather(*tasks)

#     write_tasks = []
#     for file, elements in results:
#         output_file = output_dir / f"{file.stem}_elements.json"
#         write_tasks.append(write_json(output_file, elements))

#     await asyncio.gather(*write_tasks)


# if __name__ == "__main__":
#     input_folder = Path("data")
#     output_folder = Path("parsed_output")

#     asyncio.run(process_folder(input_folder, output_folder))