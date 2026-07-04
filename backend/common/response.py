from rest_framework.response import Response
from rest_framework import status as http_status


def success_response(data=None, message='操作成功', status_code=http_status.HTTP_200_OK):
    """Build a standardized success response.

    Args:
        data: The response data payload.
        message: A human-readable success message.
        status_code: The HTTP status code.

    Returns:
        A DRF Response object with a consistent structure.
    """
    response_data = {
        'code': 0,
        'message': message,
    }
    if data is not None:
        response_data['data'] = data
    return Response(response_data, status=status_code)


def error_response(message='操作失败', errors=None, status_code=http_status.HTTP_400_BAD_REQUEST):
    """Build a standardized error response.

    Args:
        message: A human-readable error message.
        errors: Detailed error information (e.g., field-level validation errors).
        status_code: The HTTP status code.

    Returns:
        A DRF Response object with a consistent error structure.
    """
    response_data = {
        'code': 1,
        'message': message,
    }
    if errors is not None:
        response_data['errors'] = errors
    return Response(response_data, status=status_code)
