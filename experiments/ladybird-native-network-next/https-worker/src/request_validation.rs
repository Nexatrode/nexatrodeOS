#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Command {
    Cancel,
    Get,
    CspReport,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    Request,
    Payload,
    Origin,
    ReportOrigin,
}

/// Validate the fixed IPC fields before reading shared URL or upload bytes.
pub fn classify(
    magic: u32,
    expected_magic: u32,
    command: u32,
    url_length: usize,
    payload_length: usize,
    origin_length: usize,
    report_body_max: usize,
) -> Result<Command, Error> {
    // Cancellation retains its existing command semantics and carries no payload.
    if command == 2 {
        return Ok(Command::Cancel);
    }
    if magic != expected_magic || !matches!(command, 1 | 3) || url_length == 0 || url_length > 2047
    {
        return Err(Error::Request);
    }
    if (command == 1 && payload_length > 1000)
        || (command == 3 && (payload_length == 0 || payload_length > report_body_max))
    {
        return Err(Error::Payload);
    }
    if origin_length > 1023 {
        return Err(Error::Origin);
    }
    if command == 3 && origin_length != 0 {
        return Err(Error::ReportOrigin);
    }
    Ok(if command == 3 {
        Command::CspReport
    } else {
        Command::Get
    })
}

#[cfg(test)]
mod tests {
    use super::{Command, Error, classify};

    const MAGIC: u32 = 0x31535448;
    const REPORT_MAX: usize = 16 * 1024;

    #[test]
    fn only_get_cancel_and_bounded_report_commands_are_accepted() {
        assert_eq!(
            classify(MAGIC, MAGIC, 1, 1, 0, 0, REPORT_MAX),
            Ok(Command::Get)
        );
        assert_eq!(
            classify(MAGIC, MAGIC, 2, 0, 0, 0, REPORT_MAX),
            Ok(Command::Cancel)
        );
        assert_eq!(
            classify(MAGIC, MAGIC, 3, 1, 1, 0, REPORT_MAX),
            Ok(Command::CspReport)
        );
        assert_eq!(
            classify(MAGIC, MAGIC, 3, 2047, REPORT_MAX, 0, REPORT_MAX),
            Ok(Command::CspReport)
        );
    }

    #[test]
    fn malformed_command_metadata_fails_closed() {
        for command in [0, 4, u32::MAX] {
            assert_eq!(
                classify(MAGIC, MAGIC, command, 1, 0, 0, REPORT_MAX),
                Err(Error::Request)
            );
        }
        assert_eq!(
            classify(0, MAGIC, 1, 1, 0, 0, REPORT_MAX),
            Err(Error::Request)
        );
        assert_eq!(
            classify(MAGIC, MAGIC, 1, 0, 0, 0, REPORT_MAX),
            Err(Error::Request)
        );
        assert_eq!(
            classify(MAGIC, MAGIC, 1, 2048, 0, 0, REPORT_MAX),
            Err(Error::Request)
        );
        assert_eq!(
            classify(MAGIC, MAGIC, 1, 1, 0, 1024, REPORT_MAX),
            Err(Error::Origin)
        );
        assert_eq!(
            classify(MAGIC, MAGIC, 3, 1, 1, 1, REPORT_MAX),
            Err(Error::ReportOrigin)
        );
    }

    #[test]
    fn get_cookie_and_report_body_lengths_are_bounded() {
        assert_eq!(
            classify(MAGIC, MAGIC, 1, 1, 1000, 0, REPORT_MAX),
            Ok(Command::Get)
        );
        assert_eq!(
            classify(MAGIC, MAGIC, 1, 1, 1001, 0, REPORT_MAX),
            Err(Error::Payload)
        );
        assert_eq!(
            classify(MAGIC, MAGIC, 3, 1, 0, 0, REPORT_MAX),
            Err(Error::Payload)
        );
        assert_eq!(
            classify(MAGIC, MAGIC, 3, 1, REPORT_MAX + 1, 0, REPORT_MAX),
            Err(Error::Payload)
        );
    }
}
