"""Alternative loader: import a database from the driver export files (schema.tql + data.typedb) with the official
TypeDB Python driver (pip install typedb-driver==3.14.*). The HTTP runner does not need this: it loads
schema.tql + data.tql (plain TypeQL) itself.

    python3 -I import_driver.py --address 127.0.0.1:1729 --database tlp1 --schema schema.tql --data data.typedb
"""
import argparse

from typedb.driver import Credentials, DriverOptions, DriverTlsConfig, TypeDB


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", required=True)
    ap.add_argument("--database", required=True)
    ap.add_argument("--schema", required=True)
    ap.add_argument("--data", required=True)
    a = ap.parse_args()
    with TypeDB.driver(a.address, Credentials("admin", "password"), DriverOptions(DriverTlsConfig.disabled())) as d:
        if d.databases.contains(a.database):
            d.databases.get(a.database).delete()
        d.databases.import_from_file(a.database, open(a.schema).read(), a.data)
        print("imported", a.database)


if __name__ == "__main__":
    main()
