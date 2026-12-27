export async function sendServiceResult(serviceCall, response, next) {
  try {
    const result = await serviceCall();
    response.status(result.status).json(result.body);
  } catch (error) {
    next(error);
  }
}

export function handleServiceRequest(getServiceResult) {
  return (request, response, next) =>
    sendServiceResult(() => getServiceResult(request), response, next);
}

export async function sendRouteResult(runRoute, response, next) {
  try {
    await runRoute();
  } catch (error) {
    next(error);
  }
}

export function handleRouteRequest(runRoute) {
  return (request, response, next) =>
    sendRouteResult(() => runRoute(request, response), response, next);
}
