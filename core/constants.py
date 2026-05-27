divar_category_api = 'https://s100.divarcdn.com/static/public/search/filters-config.json'
divar_map_api = 'https://map.divarcdn.com/places-web.json'
divar_filters_api = 'https://api.divar.ir/v8/postlist/w/filters'
divar_product_api = 'https://api.divar.ir/v8/posts-v2/web/{}' #add product id at the end
divar_products_list_api = 'https://api.divar.ir/v8/postlist/w/search'



get_filters_payload = {"city_ids":'',"data":{"form_data":{"data":{"category":{"str":{"value":''}}}},"server_payload":{"@type":"type.googleapis.com/widgets.SearchData.ServerPayload","additional_form_data":{"data":{"sort":{"str":{"value":"sort_date"}}}}}},"source_view":"CATEGORY"}

products_list_payload = {
    "city_ids": [
    ],
    "pagination_data": {
        "@type": "type.googleapis.com/post_list.PaginationData",
        "page": 1,
        "layer_page": 1,
        "search_uid": "",
    },
    "disable_recommendation": False,
    "search_data": {
        "form_data": {
            "data": {
                "category": {
                    "str": {
                        "value": ""
                    }
                }
            }
        },
        "server_payload": {
            "@type": "type.googleapis.com/widgets.SearchData.ServerPayload",
            "additional_form_data": {
                "data": {
                    "sort": {
                        "str": {
                            "value": "sort_date"
                        }
                    }
                }
            }
        }
    }
}