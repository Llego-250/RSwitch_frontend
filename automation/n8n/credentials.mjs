const { SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD } = process.env;
const port = Number(SMTP_PORT);
console.log(
  JSON.stringify([
    {
      id: "rdipSmtp00000000",
      name: "RDIP SMTP",
      type: "smtp",
      data: {
        host: SMTP_HOST,
        port,
        user: SMTP_USERNAME,
        password: SMTP_PASSWORD,
        secure: port === 465,
        disableStartTls: !SMTP_USERNAME,
      },
    },
  ]),
);
