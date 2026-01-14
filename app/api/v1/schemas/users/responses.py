from pegasus_framework.business.users.dto.base import UserBaseDTO

class UserResponse(UserBaseDTO):
    id: int
    habilited: bool

    model_config = {
        "from_attributes": True
    }