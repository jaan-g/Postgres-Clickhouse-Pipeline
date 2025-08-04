# tests/test_load.py

from datetime import datetime
from src.etl.load import upsert_dimensions

def test_upsert_dimensions_calls_insert_correctly(mocker):
    """
    Tests that the upsert_dimensions function calls the ClickHouse client's
    insert method with the correct table name, data, and column names.
    """
    mock_ch_client = mocker.MagicMock()

    # Create fake input data
    adv_cols = ['id', 'name', 'updated_at', 'created_at']
    adv_rows = [(1, 'Test Ad Inc.', datetime.now(), datetime.now())]
    
    camp_cols = ['id', 'name', 'advertiser_id'] 
    camp_rows = [(101, 'Test Campaign', 1)]
    
    upsert_dimensions(mock_ch_client, (adv_cols, adv_rows), (camp_cols, camp_rows))
    assert mock_ch_client.insert.call_count == 2
    
    # Check the call for the advertiser table
    adv_call_args = mock_ch_client.insert.call_args_list[0]
    assert adv_call_args.args[0] == "ads.advertiser_dim"
    assert adv_call_args.args[1] == adv_rows
    assert adv_call_args.kwargs['column_names'] == adv_cols

    # Check the call for the campaign table
    camp_call_args = mock_ch_client.insert.call_args_list[1]
    assert camp_call_args.args[0] == "ads.campaign_dim"
    assert camp_call_args.args[1] == camp_rows
    assert camp_call_args.kwargs['column_names'] == camp_cols