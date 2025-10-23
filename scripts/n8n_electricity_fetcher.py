#!/usr/bin/env python3
"""
n8n 电费查询脚本
用于每日获取国家电网的电费余额和用电量数据

使用方法:
python n8n_electricity_fetcher.py --phone 手机号 --password 密码 [--days 7]

返回JSON格式数据，可直接在n8n中使用
"""
import json
import logging
import os
import sys
import argparse
import time
from datetime import datetime

from const import BALANCE_URL, ELECTRIC_USAGE_URL
from data_fetcher import DataFetcher


def setup_logging():
    """配置日志"""
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    format = logging.Formatter("%(asctime)s [%(levelname)-8s] %(message)s", "%Y-%m-%d %H:%M:%S")
    sh = logging.StreamHandler(stream=sys.stdout)
    sh.setFormatter(format)
    logger.addHandler(sh)


def fetch_electricity_data(phone_number, password, retention_days=7):
    """
    获取电费数据
    
    参数:
        phone_number: 国家电网登录手机号
        password: 登录密码
        retention_days: 获取的天数 (7 或 30)
    
    返回:
        dict: 包含所有用电数据的字典
    """
    # 设置环境变量（如果不在Docker中）
    if 'PYTHON_IN_DOCKER' not in os.environ:
        os.environ["ENABLE_DATABASE_STORAGE"] = "false"
        os.environ["DATA_RETENTION_DAYS"] = str(retention_days)
        os.environ["RETRY_TIMES_LIMIT"] = "5"
        os.environ["DRIVER_IMPLICITY_WAIT_TIME"] = "60"
        os.environ["LOGIN_EXPECTED_TIME"] = "10"
        os.environ["RETRY_WAIT_TIME_OFFSET_UNIT"] = "15"
        os.environ["IGNORE_USER_ID"] = ""
    
    fetcher = DataFetcher(phone_number, password)
    
    # 获取驱动
    driver = fetcher._get_webdriver()
    result = {
        "success": False,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "users": []
    }
    
    try:
        # 登录
        logging.info("正在登录国家电网...")
        if not fetcher._login(driver):
            result["error"] = "登录失败，请检查账号密码"
            return result
        
        logging.info("登录成功！")
        
        # 获取用户ID列表
        user_id_list = fetcher._get_user_ids(driver)
        if not user_id_list:
            logging.error("未获取到任何用户ID")
            result["error"] = "未获取到任何用户ID"
            return result
        logging.info(f"共获取到 {len(user_id_list)} 个用户ID: {user_id_list}")
        
        # 遍历每个用户ID获取数据
        for userid_index, user_id in enumerate(user_id_list):
            try:
                # 切换到余额页面
                driver.get(BALANCE_URL)
                time.sleep(fetcher.RETRY_WAIT_TIME_OFFSET_UNIT)
                fetcher._choose_current_userid(driver, userid_index)
                time.sleep(fetcher.RETRY_WAIT_TIME_OFFSET_UNIT)
                
                current_userid = fetcher._get_current_userid(driver)
                
                # 获取余额
                balance = fetcher._get_electric_balance(driver)
                
                # 切换到用电量页面
                driver.get(ELECTRIC_USAGE_URL)
                time.sleep(fetcher.RETRY_WAIT_TIME_OFFSET_UNIT)
                fetcher._choose_current_userid(driver, userid_index)
                time.sleep(fetcher.RETRY_WAIT_TIME_OFFSET_UNIT)
                
                # 获取年度数据
                yearly_usage, yearly_charge = fetcher._get_yearly_data(driver)
                
                # 获取月度数据
                month, month_usage, month_charge = fetcher._get_month_usage(driver)
                
                # 获取最近一天用电量
                last_daily_date = None
                last_daily_usage = None
                yesterday_data = fetcher._get_yesterday_usage(driver)
                if isinstance(yesterday_data, tuple) and len(yesterday_data) == 2:
                    last_daily_date, last_daily_usage = yesterday_data
                
                # 获取每日用电量数据
                dates = []
                daily_usages = []
                daily_data = fetcher._get_daily_usage_data(driver)
                if isinstance(daily_data, tuple) and len(daily_data) == 2:
                    dates, daily_usages = daily_data
                
                # 构建该用户的数据
                user_data = {
                    "user_id": current_userid,
                    "balance": balance,
                    "balance_unit": "CNY",
                    "last_daily": {
                        "date": last_daily_date,
                        "usage": last_daily_usage,
                        "unit": "kWh"
                    },
                    "yearly": {
                        "usage": yearly_usage,
                        "charge": yearly_charge,
                        "usage_unit": "kWh",
                        "charge_unit": "CNY"
                    },
                    "monthly": {
                        "months": month if month else [],
                        "usage": month_usage if month_usage else [],
                        "charge": month_charge if month_charge else [],
                        "unit": "kWh/CNY"
                    },
                    "daily_history": []
                }
                
                # 添加每日历史数据
                if dates and daily_usages:
                    for date, usage in zip(dates, daily_usages):
                        try:
                            usage_value = float(usage)
                        except (TypeError, ValueError):
                            logging.debug(f"无法解析 {date} 的用电量：{usage}")
                            continue
                        user_data["daily_history"].append({
                            "date": date,
                            "usage": usage_value,
                            "unit": "kWh"
                        })
                
                result["users"].append(user_data)
                logging.info(f"用户 {current_userid} 数据获取成功")
                
            except Exception as e:
                logging.error(f"获取用户 {user_id} 数据失败: {str(e)}")
                result["users"].append({
                    "user_id": user_id,
                    "error": str(e)
                })
                continue
        
        result["success"] = True
        
    except Exception as e:
        logging.error(f"数据获取失败: {str(e)}")
        result["error"] = str(e)
    
    finally:
        driver.quit()
        logging.info("浏览器已关闭")
    
    return result


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='n8n电费查询脚本')
    parser.add_argument('--phone', required=True, help='国家电网登录手机号')
    parser.add_argument('--password', required=True, help='登录密码')
    parser.add_argument('--days', type=int, default=7, choices=[7, 30], 
                        help='获取的天数 (7或30，默认7)')
    parser.add_argument('--output', choices=['json', 'pretty'], default='json',
                        help='输出格式 (json=紧凑JSON, pretty=格式化JSON)')
    
    args = parser.parse_args()
    
    # 设置日志
    setup_logging()
    
    # 获取数据
    logging.info("="*60)
    logging.info("n8n 国家电网电费查询脚本")
    logging.info(f"手机号: {args.phone}")
    logging.info(f"查询天数: {args.days}")
    logging.info("="*60)
    
    result = fetch_electricity_data(args.phone, args.password, args.days)
    
    # 输出结果
    if args.output == 'pretty':
        print("\n" + "="*60)
        print("查询结果:")
        print("="*60)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        # 输出紧凑JSON，方便n8n解析
        print(json.dumps(result, ensure_ascii=False))
    
    # 根据成功与否返回不同的退出码
    sys.exit(0 if result["success"] else 1)


if __name__ == "__main__":
    main()
