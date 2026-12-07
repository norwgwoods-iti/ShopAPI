from pydantic import ConfigDict

from shopapi.schemas.auth import AuthResponseSchema, TokenResponseSchema
from shopapi.schemas.cart import CartItemResponseSchema, CartListResponseSchema
from shopapi.schemas.category import CategoryResponseSchema
from shopapi.schemas.product import ProductResponseSchema, ProductListResponseSchema, ProductStatusUpdateResponseSchema


class StrictCategoryResponse(CategoryResponseSchema):
    model_config = ConfigDict(from_attributes=True, extra='forbid')



class StrictProductResponse(ProductResponseSchema):
    model_config = ConfigDict(from_attributes=True, extra='forbid')

class StrictProductListResponse(ProductListResponseSchema):
    items: list[StrictProductResponse]

    model_config = ConfigDict(from_attributes=True, extra='forbid')




class StrictCartItemResponse(CartItemResponseSchema):
    model_config = ConfigDict(from_attributes=True, extra='forbid')

class StrictCartListResponse(CartListResponseSchema):
    items: list[StrictCartItemResponse]
    model_config = ConfigDict(from_attributes=True, extra='forbid')




class StrictProductStatusUpdateResponse(ProductStatusUpdateResponseSchema):
    model_config = ConfigDict(from_attributes=True, extra='forbid')




class StrictAuthResponse(AuthResponseSchema):
    model_config = ConfigDict(from_attributes=True, extra='forbid')

class StrictTokenResponse(TokenResponseSchema):
    model_config = ConfigDict(from_attributes=True, extra='forbid')