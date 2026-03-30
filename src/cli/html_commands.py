"""HTML extraction command handlers."""
import sys


def handle_html_extraction(args) -> None:
    """
    Handle the --extract-html command.

    Args:
        args: Parsed command-line arguments
    """
    from src.models.extraction_data import HtmlExtractionConfig
    from src.services.html_extractor import HtmlExtractor

    if not args.output:
        print("Error: --output is required with --extract-html")
        sys.exit(1)

    config = HtmlExtractionConfig(
        input_pattern=args.extract_html,
        output_path=args.output,
        translation_function=getattr(args, 'translation_function', 't'),
        create_backup=not getattr(args, 'no_backup', False),
        dry_run=getattr(args, 'dry_run', False),
    )

    result = HtmlExtractor.extract_and_replace(config)
    _print_extraction_summary(result, config.dry_run)


def _print_extraction_summary(result, dry_run: bool = False) -> None:
    """
    Print a summary of the extraction operation.

    Args:
        result: ExtractionResult from the extraction operation
        dry_run: Whether this was a dry run
    """
    print("\n" + "=" * 40)
    if dry_run:
        print("HTML/Twig Extraction Preview (DRY RUN)")
    else:
        print("HTML/Twig Extraction Complete")
    print("=" * 40)

    print(f"Files processed:      {result.files_processed}")
    print(f"Strings extracted:    {result.total_strings_extracted}")
    print(f"  - Added to JSON:    {result.strings_added}")
    print(f"  - Skipped (existing): {result.strings_skipped}")

    if not dry_run:
        print(f"Files modified:       {result.files_modified}")

    print(f"JSON output:          {result.json_output_path}")

    if result.file_results:
        print("\nProcessed files:")
        for file_result in result.file_results:
            count = len(file_result.extracted_items)
            print(f"  - {file_result.file_path.name} ({count} strings)")

    if result.errors:
        print("\nErrors:")
        for error in result.errors:
            print(f"  - {error}")
