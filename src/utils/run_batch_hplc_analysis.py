
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Author: M. Vanzella

Description:
Offline tool that re-runs HPLC peak analysis over saved spectra in batch.
Optionally calculates yield, conversion and side-product parameters.
"""

import asyncio
import os
from datetime import datetime

from src.analysis.ct_analyser import Analyser

RT_TOLERANCE = 0.03  # Retention time matching tolerance (min)

def get_float_input(prompt: str) -> float:
    """Ask for a valid numerical input."""
    while True:
        try:
            return float(input(prompt))
        except ValueError:
            print("Please enter a valid number.")


def configure_parameters() -> list:
    """Ask which parameters should be calculated."""

    print("\nWould you like to calculate an additional parameter?")
    answer = input("Calculate parameter? (y/n): ").strip().lower()

    if answer not in ("y", "yes"):
        return []

    print("\nAvailable parameters:")
    print("0: Absolute yield")
    print("1: Yield relative to internal standard")
    print("2: Conversion")
    print("3: Side-product 1 absolute yield")
    print("4: Side-product 1 relative yield")
    print("5: Side-product 2 absolute yield")
    print("6: Side-product 2 relative yield")
    print("7: Side-product 3 absolute yield")
    print("8: Side-product 3 relative yield")

    print("\nYou can select multiple parameters, separated by commas.")
    print("Example: 0, 2, 4")

    while True:
        selection = input("Select parameter(s): ")

        try:
            selected = sorted(set(
                int(item.strip()) for item in selection.split(",")
            ))

            if not selected or any(p not in range(9) for p in selected):
                raise ValueError

            break

        except ValueError:
            print("Invalid selection. Please enter numbers from 0 to 8.")

    parameters = []

    for parameter in selected:

        print(f"\n--- Configure parameter {parameter} ---")

        config = {"type": parameter}

        if parameter == 0:
            print("Absolute yield")
            config["product_rt"] = get_float_input("Product retention time (min): ")
            config["factor"] = get_float_input("Conversion factor: ")

        elif parameter == 1:
            print("Yield relative to internal standard")
            config["product_rt"] = get_float_input("Product retention time (min): ")
            config["is_rt"] = get_float_input("Internal standard retention time (min): ")
            config["factor"] = get_float_input("Conversion factor: ")

        elif parameter == 2:
            print("Conversion")
            config["starting_material_rt"] = get_float_input("Starting material retention time (min): ")
            config["factor"] = get_float_input("Conversion factor (normalisation factor): ")

        elif parameter == 3:
            print("Side-product 1 absolute yield")
            config["side_product_1_rt"] = get_float_input("Side-product 1 retention time (min): ")
            config["factor_side_1"] = get_float_input("Conversion factor: ")

        elif parameter == 4:
            print("Side-product 1 relative yield")
            config["side_product_1_rt"] = get_float_input("Side-product 1 retention time (min): ")
            config["is_rt"] = get_float_input("Internal standard retention time (min): ")
            config["factor_side_1"] = get_float_input("Conversion factor: ")

        elif parameter == 5:
            print("Side-product 2 absolute yield")
            config["side_product_2_rt"] = get_float_input("Side-product 2 retention time (min): ")
            config["factor_side_2"] = get_float_input("Conversion factor: ")

        elif parameter == 6:
            print("Side-product 2 relative yield")
            config["side_product_2_rt"] = get_float_input("Side-product 2 retention time (min): ")
            config["is_rt"] = get_float_input("Internal standard retention time (min): ")
            config["factor_side_2"] = get_float_input("Conversion factor: ")

        elif parameter == 7:
            print("Side-product 3 absolute yield")
            config["side_product_3_rt"] = get_float_input("Side-product 3 retention time (min): ")
            config["factor_side_3"] = get_float_input("Conversion factor: ")

        elif parameter == 8:
            print("Side-product 3 relative yield")
            config["side_product_3_rt"] = get_float_input("Side-product 3 retention time (min): ")
            config["is_rt"] = get_float_input("Internal standard retention time (min): ")
            config["factor_side_3"] = get_float_input("Conversion factor: ")

        parameters.append(config)

    return parameters


def get_peak_integral(run_result, target_rt: float) -> float:
    """
    Return the integral of the peak closest to the specified
    retention time, provided it is within RT_TOLERANCE.
    """
    differences = abs(run_result["peak_rt"] - target_rt)
    closest_index = differences.idxmin()
    closest_difference = differences.loc[closest_index]
    if closest_difference > RT_TOLERANCE:
        raise ValueError(f"No peak found at RT {target_rt:.4f} min (closest peak: {run_result.loc[closest_index, 'peak_rt']:.4f} min)")
    return float(run_result.loc[closest_index, "integral"])


# ---------------------------------------------------------
# Parameter calculations
# ---------------------------------------------------------

def calculate_parameters(run_result, parameters: list) -> list:
    """Calculate all selected parameters for one chromatogram."""

    results = []

    for config in parameters:

        parameter = config["type"]
        factor = config.get("factor", 0)
        factor_side_prod_1 = config.get("factor_side_1", 0)
        factor_side_prod_2 = config.get("factor_side_2", 0)
        factor_side_prod_3 = config.get("factor_side_3", 0)

        if parameter == 0:
            product_integral = get_peak_integral(run_result, config["product_rt"])
            value = product_integral * factor * 100
            name = "Absolute yield"

        elif parameter == 1:
            product_integral = get_peak_integral(run_result, config["product_rt"])
            is_integral = get_peak_integral(run_result, config["is_rt"])
            if is_integral == 0:
                raise ZeroDivisionError("Internal standard integral is zero.")
            value = (product_integral / is_integral) * factor
            name = "Yield relative to internal standard"

        elif parameter == 2:
            starting_material_integral = get_peak_integral(run_result, config["starting_material_rt"])
            remaining_fraction = starting_material_integral * factor
            value = (1 - remaining_fraction) * 100
            name = "Conversion"

        elif parameter == 3:
            side_product_integral = get_peak_integral(run_result, config["side_product_1_rt"])
            value = side_product_integral * factor_side_prod_1
            name = "Side-product 1 absolute yield"

        elif parameter == 4:
            side_product_integral = get_peak_integral(run_result, config["side_product_1_rt"])
            is_integral = get_peak_integral(run_result, config["is_rt"])
            if is_integral == 0:
                raise ZeroDivisionError("Internal standard integral is zero.")
            value = (side_product_integral / is_integral) * factor_side_prod_1
            name = "Side-product 1 relative yield"

        elif parameter == 5:
            side_product_integral = get_peak_integral(run_result, config["side_product_2_rt"])
            value = side_product_integral * factor_side_prod_2
            name = "Side-product 2 absolute yield"

        elif parameter == 6:
            side_product_integral = get_peak_integral(run_result, config["side_product_2_rt"])
            is_integral = get_peak_integral(run_result, config["is_rt"])
            if is_integral == 0:
                raise ZeroDivisionError("Internal standard integral is zero.")
            value = (side_product_integral / is_integral) * factor_side_prod_2
            name = "Side-product 2 relative yield"

        elif parameter == 7:
            side_product_integral = get_peak_integral(run_result, config["side_product_3_rt"])
            value = side_product_integral * factor_side_prod_3
            name = "Side-product 3 absolute yield"

        elif parameter == 8:
            side_product_integral = get_peak_integral(run_result, config["side_product_3_rt"])
            is_integral = get_peak_integral(run_result, config["is_rt"])
            if is_integral == 0:
                raise ZeroDivisionError("Internal standard integral is zero.")
            value = (side_product_integral / is_integral) * factor_side_prod_3
            name = "Side-product 3 relative yield"

        results.append((name, value))

    return results


async def run_batch_hplc_analysis(path: str) -> None:
    """
    Performs analysis on a specified path.

    Args:
        path (str): Path of the folder containing HPLC spectra.
    """

    if not os.path.isdir(path):
        raise NotADirectoryError(f"Directory does not exist: {path}")
    analyser = Analyser()
    parameters = configure_parameters()
    output_path = os.path.join(path, "Analysis_results_summary.txt")
    date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    files = sorted(
        file for file in os.listdir(path)
        if file.lower().endswith(".dx")
        and file.lower() != "gradient.dx"
    )

    print(f"\nAnalysing {len(files)} file(s) in directory: {path}\n{'-' * 90}\n")

    with open(output_path, "w", encoding="utf-8") as report:
        report.write("HPLC Analysis results\n")
        report.write(f"Input directory: {os.path.abspath(path)}\n")
        report.write(f"Analysis date: {date}\n")
        report.write(f"Number of files: {len(files)}\n")
        report.write("=" * 90 + "\n\n")

        for index, file in enumerate(files, start=1):

            sample_filepath = os.path.join(path, file)

            heading = f"[{index}/{len(files)}] Analysing file: {file}"

            print(f"{heading}\n")
            report.write(f"{heading}\n")

            try:
                run_result = analyser.run_analysis(sample_filepath=sample_filepath)
                if run_result is None or run_result.empty:
                    message = "No peaks found."

                    print(message)
                    report.write(f"{message}\n")

                else:

                    print("\nPeaks found:")
                    report.write("Peaks found:\n")

                    header = (
                        f"{'Peak':<12}"
                        f"{'Retention time (min)':<25}"
                        f"{'Integral':<20}"
                        f"{'Height':<20}"
                    )

                    print(header)
                    print("-" * 90)

                    report.write(header + "\n")
                    report.write("-" * 90 + "\n")

                    # Print peak table
                    for peak_index, (_, peak) in enumerate(
                        run_result.iterrows(), start=1
                    ):

                        row = (
                            f"{peak_index:<12}"
                            f"{peak['peak_rt']:<25.4f}"
                            f"{peak['integral']:<20.4f}"
                            f"{peak['peak_height']:<20.4f}"
                        )

                        print(row)
                        report.write(row + "\n")

                    # Calculate additional parameters
                    if parameters:

                        print("\nCalculated parameters:")
                        report.write("\nCalculated parameters:\n")

                        try:
                            calculated = calculate_parameters(run_result, parameters)

                            for name, value in calculated:

                                result_line = (
                                    f"{name}: {value:.2f}"
                                )

                                print(result_line)
                                report.write(result_line + "\n")

                        except Exception as exc:

                            error_message = (
                                f"ERROR calculating parameters: "
                                f"{type(exc).__name__}: {exc}"
                            )

                            print(error_message)
                            report.write(error_message + "\n")

                message = (
                    "Chromatogram images saved at "
                    "'ChromTroller/src/results/chromatograms' "
                    f"under today's date ({date})"
                )

                print(f"\n{message}")
                report.write(f"\n{message}\n")

            except Exception as exc:

                error_message = (
                    f"ERROR analysing {file}: "
                    f"{type(exc).__name__}: {exc}"
                )

                print(error_message)
                report.write(error_message + "\n")

            print("\n" + "-" * 90 + "\n")
            report.write("\n" + "=" * 90 + "\n\n")

    print(f"Batch analysis report saved to: {output_path}")


if __name__ == "__main__":
    path = r"C:\Users\mvanzel\Documents\Projects\7. Polymers - batch\PACO_data\PACO_results\XL_001_PACO\Results\LC-MS\XL_001_PACO_15_reactions.rslt"
    asyncio.run(run_batch_hplc_analysis(path))
