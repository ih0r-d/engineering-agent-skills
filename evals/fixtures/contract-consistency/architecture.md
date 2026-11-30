# Import architecture

## Data lifetime

The importer owns the temporary upload.\n\nProcessing removes it on success or failure.

See the [accepted decision](adr/001-delete-temporary-uploads.md#decision).
