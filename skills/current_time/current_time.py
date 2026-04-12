#!/usr/bin/env python
import sys
from datetime import datetime


def main():
    # 인자에 --with-time 이 포함되면 시분초까지 출력
    with_time = any(arg in ("--with-time", "-t") for arg in sys.argv[1:])

    now = datetime.now()

    if with_time:
        # 날짜 + 시분초
        print(now.strftime("%Y-%m-%d %H:%M:%S"))
    else:
        # 날짜만
        print(now.strftime("%Y-%m-%d"))


if __name__ == "__main__":
    main()
